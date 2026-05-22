"""AgentRunner — coordina LLM + tools + engines.

Implementa el loop de tool-use agnóstico de provider:

  1. Resolver engine via id_afiliado (si llega como hint en el request).
  2. Atajo de triage: evaluar último user message; si es bandera roja, responder
     SIN llamar al LLM (latencia crítica para emergencias).
  3. Construir system prompt con el nombre de la aseguradora resuelta.
  4. Truncar historial a últimos N turnos (preservando integridad assistant/tool).
  5. Loop hasta `max_iterations`:
     - llm.complete(...) -> (text, tool_calls)
     - Sin tool_calls -> respuesta final.
     - Con tool_calls -> dispatch + agregar tool_results al historial.
"""
from __future__ import annotations

import logging
import time
from typing import Any

from app.agent.prompts import build_system_prompt
from app.agent.tool_dispatch import TOOLS_ENGINE, invoke
from app.agent.tool_specs import TOOL_SPECS
from app.domain.exceptions import LLMProviderError
from app.domain.models import (
    Branding,
    Message,
    MessageRole,
    ToolCallRequest,
    ToolCallResult,
    TriageResult,
    TipoUrgencia,
)
from app.domain.triage import build_triage_response, evaluar_urgencia
from app.engines.base import InsuranceEngine
from app.engines.registry import EngineRegistry, get_default_registry
from app.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class AgentRunResult:
    """Resultado de `AgentRunner.run()` para uso por el endpoint no-stream."""

    def __init__(
        self,
        assistant_text: str,
        tool_log: list[dict],
        iteraciones: int,
        branding: Branding | None = None,
        triage: TriageResult | None = None,
    ) -> None:
        self.assistant_text = assistant_text
        self.tool_log = tool_log
        self.iteraciones = iteraciones
        self.branding = branding
        self.triage = triage


class AgentRunner:
    def __init__(
        self,
        llm: LLMProvider,
        registry: EngineRegistry | None = None,
        max_iterations: int = 8,
        max_history: int = 10,
    ) -> None:
        self.llm = llm
        self.registry = registry or get_default_registry()
        self.max_iterations = max_iterations
        self.max_history = max_history

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _resolve_engine(self, id_afiliado: str | None) -> InsuranceEngine | None:
        if not id_afiliado:
            return None
        return self.registry.resolve(id_afiliado)

    @staticmethod
    def _extract_id_from_args(args: dict[str, Any]) -> str | None:
        if not args:
            return None
        return args.get("id_afiliado") or args.get("idAfiliado")

    def _truncate_history(self, messages: list[Message]) -> list[Message]:
        """Trunca a últimos N preservando pares assistant.tool_calls/tool_results.

        Si el corte caería entre un assistant con tool_calls y los tool_results
        correspondientes, retrocede para no romper la integridad del par.
        """
        if len(messages) <= self.max_history:
            return list(messages)

        cut = len(messages) - self.max_history
        # No empezar con role=tool huérfano
        while cut < len(messages) and messages[cut].role == MessageRole.TOOL:
            cut -= 1
            if cut < 0:
                cut = 0
                break
        return list(messages[cut:])

    @staticmethod
    def _last_user_text(messages: list[Message]) -> str | None:
        for m in reversed(messages):
            if m.role == MessageRole.USER and m.content:
                return m.content
        return None

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    async def run(
        self,
        messages_in: list[Message],
        hint_id_afiliado: str | None = None,
    ) -> AgentRunResult:
        """Ejecuta el agente en modo no-stream.

        Returns:
            AgentRunResult con assistant_text + tool_log + iteraciones.
        """
        # 1. Resolver engine
        engine = self._resolve_engine(hint_id_afiliado)
        branding = engine.get_branding() if engine else None

        # 2. Triage shortcut (REQ-AGENT-001, REQ-TRIAGE-002/003)
        last_user = self._last_user_text(messages_in)
        if last_user:
            triage = evaluar_urgencia(last_user)
            if triage.tipo_urgencia != TipoUrgencia.SIN_URGENCIA:
                respuesta = build_triage_response(triage)
                tool_log = [
                    {
                        "tool": "evaluar_urgencia",
                        "args": {"texto": last_user},
                        "result": triage.model_dump(mode="json", by_alias=True),
                        "ms": 0,
                    }
                ]
                return AgentRunResult(
                    assistant_text=respuesta,
                    tool_log=tool_log,
                    iteraciones=0,
                    branding=branding,
                    triage=triage,
                )

        # 3. System prompt + history
        engine_nombre = engine.nombre if engine else None
        system = build_system_prompt(engine_nombre)
        msgs = self._truncate_history(messages_in)

        tool_log: list[dict] = []
        assistant_text_acum = ""

        # 4. Loop tool-use
        for it in range(1, self.max_iterations + 1):
            try:
                text, tool_calls = await self.llm.complete(
                    system=system,
                    messages=msgs,
                    tools=TOOL_SPECS,
                )
            except LLMProviderError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise LLMProviderError(
                    f"Fallo del provider LLM: {exc}",
                    details={"provider": getattr(self.llm, "name", "unknown")},
                ) from exc

            if text:
                assistant_text_acum = text  # último texto gana (el final)

            # Sin tool calls => respuesta final
            if not tool_calls:
                return AgentRunResult(
                    assistant_text=text or assistant_text_acum or "",
                    tool_log=tool_log,
                    iteraciones=it,
                    branding=branding,
                )

            # Agregar turno del assistant al historial
            msgs.append(
                Message(
                    role=MessageRole.ASSISTANT,
                    content=text,
                    tool_calls=tool_calls,
                )
            )

            # Ejecutar tools
            tool_results: list[ToolCallResult] = []
            for call in tool_calls:
                # Resolver engine on-the-fly si la tool lo necesita y aún no hay engine
                if call.name in TOOLS_ENGINE and engine is None:
                    id_aff = self._extract_id_from_args(call.arguments)
                    if id_aff:
                        engine = self._resolve_engine(id_aff)
                        if engine and branding is None:
                            branding = engine.get_branding()
                            engine_nombre = engine.nombre
                            system = build_system_prompt(engine_nombre)

                t0 = time.time()
                result = invoke(call.name, call.arguments, engine=engine)
                ms = int((time.time() - t0) * 1000)

                tool_log.append(
                    {
                        "tool": call.name,
                        "args": call.arguments,
                        "result": result,
                        "ms": ms,
                    }
                )
                tool_results.append(
                    ToolCallResult(
                        tool_call_id=call.id,
                        name=call.name,
                        result=result if isinstance(result, dict) else {"value": result},
                    )
                )

            msgs.append(
                Message(
                    role=MessageRole.TOOL,
                    tool_results=tool_results,
                )
            )

        # 5. Hit max iterations
        logger.warning("AgentRunner alcanzó max_iterations=%d", self.max_iterations)
        return AgentRunResult(
            assistant_text=(
                assistant_text_acum
                or "Disculpá, no pude completar tu consulta. ¿Podés reformular tu pregunta?"
            ),
            tool_log=tool_log,
            iteraciones=self.max_iterations,
            branding=branding,
        )
