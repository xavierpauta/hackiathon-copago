"""OpenAIProvider — implementación concreta con AsyncOpenAI.

Traduce los tipos neutros (Message, ToolSpec) al formato de OpenAI Chat Completions
y devuelve la respuesta como tipos neutros (StreamEvent, ToolCallRequest).

Errores del SDK (RateLimitError, APIConnectionError, AuthenticationError, etc.)
se traducen a LLMProviderError para que el handler global devuelva 502/504.
"""
from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

from openai import (
    APIConnectionError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
)

from app.domain.exceptions import LLMProviderError, LLMTimeout
from app.domain.models import (
    Message,
    MessageRole,
    StreamEvent,
    StreamEventType,
    ToolCallRequest,
)
from app.llm.base import LLMProvider, ToolSpec

logger = logging.getLogger(__name__)


def _messages_to_openai(messages: list[Message]) -> list[dict[str, Any]]:
    """Traduce Message[] al formato OpenAI Chat Completions.

    - role TOOL con tool_results se desagrega en N mensajes "tool" (uno por result).
    - role ASSISTANT con tool_calls se serializa con `tool_calls` y `arguments` como str.
    """
    out: list[dict[str, Any]] = []
    for m in messages:
        if m.role == MessageRole.TOOL:
            for tr in m.tool_results:
                out.append({
                    "role": "tool",
                    "tool_call_id": tr.tool_call_id,
                    "content": json.dumps(tr.result, ensure_ascii=False, default=str),
                })
            continue

        msg: dict[str, Any] = {"role": m.role.value}

        if m.role == MessageRole.ASSISTANT and m.tool_calls:
            # OpenAI exige tool_calls como lista de objetos function.
            msg["content"] = m.content or None
            msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False, default=str),
                    },
                }
                for tc in m.tool_calls
            ]
        else:
            msg["content"] = m.content or ""
        out.append(msg)
    return out


def _tools_to_openai(tools: list[ToolSpec]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            },
        }
        for t in tools
    ]


def _wrap_openai_errors(exc: Exception) -> LLMProviderError:
    """Mapea excepciones del SDK de OpenAI a LLMProviderError/LLMTimeout."""
    if isinstance(exc, APITimeoutError):
        return LLMTimeout(
            "Timeout llamando a OpenAI", details={"provider": "openai"}
        )
    if isinstance(exc, AuthenticationError):
        err = LLMProviderError(
            "OPENAI_API_KEY inválida o ausente",
            details={"provider": "openai"},
        )
        err.code = "LLM_API_KEY_MISSING"
        return err
    if isinstance(exc, RateLimitError):
        err = LLMProviderError(
            "Rate limit de OpenAI alcanzado",
            details={"provider": "openai"},
        )
        err.code = "LLM_RATE_LIMIT"
        return err
    if isinstance(exc, APIConnectionError):
        return LLMProviderError(
            "Fallo de conexión con OpenAI",
            details={"provider": "openai"},
        )
    if isinstance(exc, BadRequestError):
        return LLMProviderError(
            f"OpenAI rechazó el request: {exc}",
            details={"provider": "openai"},
        )
    return LLMProviderError(
        f"Error inesperado del provider OpenAI: {exc}",
        details={"provider": "openai"},
    )


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        if not api_key:
            # No levantamos acá: dejamos que la llamada concreta caiga con
            # AuthenticationError y se traduzca a LLM_API_KEY_MISSING.
            logger.warning("OpenAIProvider instanciado SIN api_key")
        self._client = AsyncOpenAI(api_key=api_key or "missing-key")
        self._model = model

    async def complete(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> tuple[str | None, list[ToolCallRequest]]:
        oai_msgs = [{"role": "system", "content": system}] + _messages_to_openai(messages)
        oai_tools = _tools_to_openai(tools) if tools else None

        try:
            kwargs: dict[str, Any] = {
                "model": self._model,
                "messages": oai_msgs,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if oai_tools:
                kwargs["tools"] = oai_tools
            resp = await self._client.chat.completions.create(**kwargs)
        except Exception as exc:
            raise _wrap_openai_errors(exc) from exc

        msg = resp.choices[0].message
        text = msg.content
        tool_calls_raw = msg.tool_calls or []

        tool_calls: list[ToolCallRequest] = []
        for tc in tool_calls_raw:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {"_raw": tc.function.arguments, "_parse_error": True}
            tool_calls.append(
                ToolCallRequest(id=tc.id, name=tc.function.name, arguments=args)
            )

        return text, tool_calls

    async def stream(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> AsyncIterator[StreamEvent]:
        """Stream de tokens + tool_calls.

        OpenAI envía tool_call.arguments en chunks; los acumulamos por index
        y emitimos `tool_call` cuando llega `finish_reason` o cuando el JSON
        está completo (lo intentamos parsear al final).
        """
        oai_msgs = [{"role": "system", "content": system}] + _messages_to_openai(messages)
        oai_tools = _tools_to_openai(tools) if tools else None

        # Buffers por index de tool_call (OpenAI los envía indexados, no por id)
        tc_buffers: dict[int, dict[str, Any]] = {}

        try:
            kwargs: dict[str, Any] = {
                "model": self._model,
                "messages": oai_msgs,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            }
            if oai_tools:
                kwargs["tools"] = oai_tools

            stream = await self._client.chat.completions.create(**kwargs)

            async for chunk in stream:
                if not chunk.choices:
                    continue
                choice = chunk.choices[0]
                delta = choice.delta

                # Token de contenido
                if delta and getattr(delta, "content", None):
                    yield StreamEvent(
                        type=StreamEventType.TOKEN,
                        data={"delta": delta.content},
                    )

                # Acumular tool_call deltas
                if delta and getattr(delta, "tool_calls", None):
                    for tc_delta in delta.tool_calls:
                        idx = tc_delta.index
                        buf = tc_buffers.setdefault(
                            idx,
                            {"id": None, "name": None, "arguments": ""},
                        )
                        if tc_delta.id:
                            buf["id"] = tc_delta.id
                        if tc_delta.function:
                            if tc_delta.function.name:
                                buf["name"] = tc_delta.function.name
                            if tc_delta.function.arguments:
                                buf["arguments"] += tc_delta.function.arguments

                # Cuando OpenAI cierra con tool_calls, parseamos y emitimos
                if choice.finish_reason == "tool_calls":
                    for idx in sorted(tc_buffers.keys()):
                        buf = tc_buffers[idx]
                        try:
                            args = json.loads(buf["arguments"] or "{}")
                        except json.JSONDecodeError:
                            args = {
                                "_raw": buf["arguments"],
                                "_parse_error": True,
                            }
                        yield StreamEvent(
                            type=StreamEventType.TOOL_CALL,
                            data={
                                "id": buf["id"] or f"call_{uuid.uuid4().hex[:8]}",
                                "name": buf["name"] or "",
                                "arguments": args,
                            },
                        )
                    tc_buffers.clear()
                # finish_reason="stop" o "length": el stream cierra; el runner detecta cierre.
        except LLMProviderError:
            raise
        except Exception as exc:
            raise _wrap_openai_errors(exc) from exc
