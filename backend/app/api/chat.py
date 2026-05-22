"""POST /api/chat — endpoint conversacional (no-stream).

Recibe historial + id_afiliado opcional, ejecuta el AgentRunner y devuelve
ChatResponse con assistant_message, branding del engine resuelto, tool log,
triage (si aplica) y métricas de iteraciones.

SSE (/api/chat/stream) queda para Fase 5; este endpoint es el fallback robusto
y la ruta primaria para el demo si el frontend aún no implementa streaming.
"""
import logging

from fastapi import APIRouter, Depends

from app.agent.runner import AgentRunner
from app.api.deps import get_agent_runner
from app.domain.models import (
    ChatRequest,
    ChatResponse,
    ToolCallLog,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse, response_model_by_alias=True)
async def chat(
    req: ChatRequest,
    runner: AgentRunner = Depends(get_agent_runner),
) -> ChatResponse:
    """Procesa un turno conversacional completo (no-stream).

    El historial llega con TODOS los mensajes; el runner trunca internamente
    al límite configurado (default 10 turnos).
    """
    result = await runner.run(
        messages_in=req.messages,
        hint_id_afiliado=req.id_afiliado,
    )

    tool_calls_log = [
        ToolCallLog(
            name=entry["tool"],
            arguments=entry.get("args") or {},
            result=_normalize_result(entry.get("result")),
            duration_ms=entry.get("ms", 0),
        )
        for entry in result.tool_log
    ]

    return ChatResponse(
        assistant_message=result.assistant_text,
        branding=result.branding,
        tool_calls_log=tool_calls_log,
        triage=result.triage,
        fallback_no_stream=True,
        iteraciones=result.iteraciones,
    )


def _normalize_result(value: object | None) -> object:
    if value is None:
        return None
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        return dump(mode="json", by_alias=True)
    return value
