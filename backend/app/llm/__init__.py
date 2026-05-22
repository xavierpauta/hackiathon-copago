"""LLM provider abstraction.

Reexporta los tipos neutros (`Message`, `ToolCallRequest`, `StreamEvent`) desde
`app.domain.models` para que callers del agente importen siempre desde acá.
"""
from app.domain.models import (
    Message,
    MessageRole,
    StreamEvent,
    StreamEventType,
    ToolCallRequest,
    ToolCallResult,
)

from app.llm.base import LLMProvider, ToolSpec

__all__ = [
    "LLMProvider",
    "Message",
    "MessageRole",
    "StreamEvent",
    "StreamEventType",
    "ToolCallRequest",
    "ToolCallResult",
    "ToolSpec",
]
