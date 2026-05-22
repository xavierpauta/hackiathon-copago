"""AnthropicProvider — STUB post-MVP.

La interfaz es estable (hereda de LLMProvider y respeta firma). La implementación
real queda como follow-up. Mapeo conocido para implementarlo después:

- system: param top-level en `messages.create(system=..., messages=...)`.
- Tools neutras -> Anthropic tools: {name, description, input_schema}
  (input_schema == parameters JSON Schema).
- Messages neutros -> bloques de contenido Anthropic:
  - role=user con content_str  -> {"role":"user","content":[{"type":"text","text":...}]}
  - role=assistant con tool_calls -> {"role":"assistant","content":[{"type":"tool_use","id","name","input":args}]}
  - role=tool con tool_results -> {"role":"user","content":[{"type":"tool_result","tool_use_id":...,"content":json}]}
- Stream Anthropic: parsear `message_start`, `content_block_delta` (texto),
  `content_block_start/stop` para tool_use (args llegan completos al stop).
"""
from collections.abc import AsyncIterator

from app.domain.models import Message, StreamEvent, ToolCallRequest
from app.llm.base import LLMProvider, ToolSpec


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(
        self,
        api_key: str,
        model: str = "claude-haiku-4-5-20251001",
    ) -> None:
        self._api_key = api_key
        self._model = model

    async def stream(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> AsyncIterator[StreamEvent]:
        raise NotImplementedError(
            "AnthropicProvider stub — interface estable, implementación pendiente. "
            "Cambie LLM_PROVIDER=openai para usar la implementación funcional."
        )
        yield  # marca la función como async generator (no se alcanza)

    async def complete(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> tuple[str | None, list[ToolCallRequest]]:
        raise NotImplementedError(
            "AnthropicProvider stub — interface estable, implementación pendiente. "
            "Cambie LLM_PROVIDER=openai para usar la implementación funcional."
        )
