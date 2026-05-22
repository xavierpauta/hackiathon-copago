"""Dispatcher central de tools.

Bifurca por categoría:
  - TOOLS_DOMAIN: independientes del engine (triage). Reciben **args y devuelven dict.
  - TOOLS_ENGINE: requieren engine resuelto. Reciben (engine, **args).

`invoke(name, args, engine)` retorna SIEMPRE un dict serializable (nunca lanza
para errores conocidos; los errores se devuelven como {"error","message"} para
que el LLM los pueda leer y decidir qué hacer).
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.domain.exceptions import DomainError
from app.domain.triage import clasificar_sintoma, evaluar_urgencia
from app.engines.base import InsuranceEngine
from pydantic import BaseModel


def _serialize(obj: Any) -> Any:
    """Convierte modelos Pydantic a dict (by_alias); pasa primitivos."""
    if isinstance(obj, BaseModel):
        return obj.model_dump(mode="json", by_alias=True)
    if isinstance(obj, list):
        return [_serialize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    return obj


# ---------------------------------------------------------------------------
# Tools de dominio — NO requieren engine.
# ---------------------------------------------------------------------------
def _tool_evaluar_urgencia(**kw: Any) -> dict:
    texto = kw.get("texto", "")
    return _serialize(evaluar_urgencia(texto))


def _tool_clasificar_sintoma(**kw: Any) -> dict:
    texto = kw.get("texto", "")
    return _serialize(clasificar_sintoma(texto))


TOOLS_DOMAIN: dict[str, Callable[..., dict]] = {
    "evaluar_urgencia": _tool_evaluar_urgencia,
    "clasificar_sintoma": _tool_clasificar_sintoma,
}


# ---------------------------------------------------------------------------
# Tools de engine — REQUIEREN engine resuelto.
# ---------------------------------------------------------------------------
def _tool_consultar_plan(engine: InsuranceEngine, **kw: Any) -> dict:
    id_afiliado = kw.get("id_afiliado") or kw.get("idAfiliado", "")
    afiliado = engine.get_afiliado(str(id_afiliado))
    if afiliado is None:
        return {
            "error": "AFILIADO_NO_ENCONTRADO",
            "message": (
                f"No encontramos el afiliado {id_afiliado} en {engine.nombre}. "
                "Verifique el número."
            ),
        }
    return {
        "afiliado": _serialize(afiliado),
        "aseguradora": {"codigo": engine.codigo, "nombre": engine.nombre},
    }


def _tool_listar_hospitales(engine: InsuranceEngine, **kw: Any) -> dict:
    especialidad = kw.get("especialidad")
    ciudad = kw.get("ciudad")
    hospitales = engine.listar_hospitales(especialidad=especialidad, ciudad=ciudad)
    return {"items": [_serialize(h) for h in hospitales], "total": len(hospitales)}


def _tool_buscar_procedimiento(engine: InsuranceEngine, **kw: Any) -> dict:
    codigo_o_alias = kw.get("codigo_o_alias") or kw.get("codigoOAlias") or kw.get("texto", "")
    proc = engine.buscar_procedimiento(str(codigo_o_alias))
    if proc is None:
        return {
            "error": "PROCEDIMIENTO_NO_ENCONTRADO",
            "message": (
                f"No encontramos un procedimiento que coincida con '{codigo_o_alias}'. "
                "Pidale al paciente más detalle o use otra descripción."
            ),
        }
    return _serialize(proc)


def _tool_calcular_copago(engine: InsuranceEngine, **kw: Any) -> dict:
    # Acepta tanto snake_case como camelCase por si el LLM se confunde
    id_afiliado = kw.get("id_afiliado") or kw.get("idAfiliado", "")
    hospital_id = kw.get("hospital_id") or kw.get("hospitalId", "")
    procedimiento_codigo = (
        kw.get("procedimiento_codigo")
        or kw.get("procedimientoCodigo")
        or kw.get("procedimiento", "")
    )
    try:
        result = engine.calcular_copago(
            id_afiliado=str(id_afiliado),
            hospital_id=str(hospital_id),
            procedimiento_codigo=str(procedimiento_codigo),
        )
    except DomainError as exc:
        return {"error": exc.code, "message": exc.message, "details": exc.details}
    return _serialize(result)


def _tool_comparar_hospitales(engine: InsuranceEngine, **kw: Any) -> dict:
    id_afiliado = kw.get("id_afiliado") or kw.get("idAfiliado", "")
    procedimiento_codigo = (
        kw.get("procedimiento_codigo")
        or kw.get("procedimientoCodigo")
        or kw.get("procedimiento", "")
    )
    ciudad = kw.get("ciudad")
    try:
        result = engine.comparar_hospitales(
            id_afiliado=str(id_afiliado),
            procedimiento_codigo=str(procedimiento_codigo),
            ciudad=ciudad,
        )
    except DomainError as exc:
        return {"error": exc.code, "message": exc.message, "details": exc.details}
    return _serialize(result)


TOOLS_ENGINE: dict[str, Callable[..., dict]] = {
    "consultar_plan": _tool_consultar_plan,
    "listar_hospitales": _tool_listar_hospitales,
    "buscar_procedimiento": _tool_buscar_procedimiento,
    "calcular_copago": _tool_calcular_copago,
    "comparar_hospitales": _tool_comparar_hospitales,
}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def invoke(
    name: str,
    args: dict[str, Any],
    engine: InsuranceEngine | None = None,
) -> dict:
    """Ejecuta la tool indicada y devuelve un dict serializable.

    Si la tool requiere engine y no hay engine resuelto, devuelve un error
    informativo (NO lanza) para que el LLM pueda leerlo y pedirle el id al usuario.
    """
    if name in TOOLS_DOMAIN:
        try:
            return TOOLS_DOMAIN[name](**(args or {}))
        except Exception as exc:  # noqa: BLE001
            return {
                "error": "TOOL_EXECUTION_ERROR",
                "message": f"Error ejecutando {name}: {exc}",
            }

    if name in TOOLS_ENGINE:
        if engine is None:
            return {
                "error": "ENGINE_NO_RESUELTO",
                "message": (
                    "Necesito tu número de afiliado (10 dígitos) para acceder a tu plan. "
                    "Por favor, compártelo."
                ),
            }
        try:
            return TOOLS_ENGINE[name](engine, **(args or {}))
        except Exception as exc:  # noqa: BLE001
            return {
                "error": "TOOL_EXECUTION_ERROR",
                "message": f"Error ejecutando {name}: {exc}",
            }

    return {
        "error": "TOOL_NOT_FOUND",
        "message": f"La tool '{name}' no existe en el sistema.",
    }
