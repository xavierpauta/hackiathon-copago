"""LLMProvider ABC + tipos neutros provider-agnostic.

Los tipos de mensajes (`Message`, `ToolCallRequest`, `StreamEvent`) viven en
`app.domain.models` y son reexportados desde `app.llm` para que los providers
concretos no dependan de `app.domain.*` directamente. `ToolSpec` queda acá
porque es un tipo "de transporte" hacia los SDK de cada provider.
"""
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from app.domain.models import Message, StreamEvent, ToolCallRequest


class ToolSpec(BaseModel):
    """Definición neutral de una tool, que cada provider traduce a su SDK.

    `parameters` es JSON Schema válido (objeto root con type=object).
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    name: str
    description: str
    parameters: dict[str, Any]


class LLMProvider(ABC):
    """Interfaz pluggable para proveedores LLM con tool use.

    Dos métodos:
      - `stream`: async iterator de eventos (token / tool_call). Se cierra
        sin emitir `done`; el AgentRunner es quien decide cuándo terminar.
      - `complete`: variante no-stream. Devuelve (texto_assistant, tool_calls).
    """

    name: str

    @abstractmethod
    async def stream(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> AsyncIterator[StreamEvent]:
        """Itera eventos del LLM en orden.

        Emite:
          - `StreamEvent(type=TOKEN, data={"delta": "..."})` por cada delta.
          - `StreamEvent(type=TOOL_CALL, data={"id","name","arguments"})` cuando
            el provider tiene argumentos JSON completos.

        En errores debe levantar `LLMProviderError`; el AgentRunner los
        traduce a `event: error` o HTTP 502 según el endpoint.
        """

    @abstractmethod
    async def complete(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolSpec],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> tuple[str | None, list[ToolCallRequest]]:
        """Variante no-stream.

        Returns:
            (assistant_text_or_None, tool_calls)
            Si tool_calls está vacío, el texto es la respuesta final.
        """
