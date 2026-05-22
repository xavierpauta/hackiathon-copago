"""Triage puro: detecta emergencias y crisis de salud mental sin LLM.

Las listas de keywords viven en `app/data/shared/sintomas.json`. Match es case-insensitive
con normalización de tildes para tolerar usuarios que escriben sin acentos.
"""
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from app.domain.models import (
    ClasificacionSintomaResult,
    TipoUrgencia,
    TriageResult,
)

_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "shared" / "sintomas.json"


@lru_cache
def _sintomas() -> dict:
    with _DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def _normalizar(texto: str) -> str:
    """Minúsculas, sin tildes, sin espacios laterales."""
    t = (texto or "").lower().strip()
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c))


def evaluar_urgencia(texto: str) -> TriageResult:
    """Clasifica `texto` en emergencia médica / crisis salud mental / sin urgencia.

    Las crisis de salud mental tienen prioridad sobre emergencias médicas porque
    el flujo de respuesta es distinto (línea MSP 171 op6 + ECU 911 respaldo).
    """
    t = _normalizar(texto)
    data = _sintomas()

    detectadas_sm = [k for k in data["salud_mental"] if _normalizar(k) in t]
    if detectadas_sm:
        return TriageResult(
            texto_evaluado=texto,
            tipo_urgencia=TipoUrgencia.CRISIS_SALUD_MENTAL,
            palabras_clave_detectadas=detectadas_sm,
            accion_recomendada=(
                "Llama YA al 171 opción 6 (línea de salud mental MSP, Lun-Dom 7:00-20:00). "
                "Si es fuera de ese horario o sentís riesgo inmediato, llamá al ECU 911 como respaldo 24/7."
            ),
            numero_emergencia="171 opción 6",
            numeros_emergencia=["171 opción 6", "ECU 911"],
            detalle=(
                "Estoy acá para escucharte. No estás solo/a y hay personas entrenadas para ayudarte ahora."
            ),
            horario_atencion="Lun-Dom 7:00-20:00 (171 opción 6)",
            fallback_24h="ECU 911 — 24/7",
        )

    detectadas_em = [k for k in data["emergencia"] if _normalizar(k) in t]
    if detectadas_em:
        return TriageResult(
            texto_evaluado=texto,
            tipo_urgencia=TipoUrgencia.EMERGENCIA_MEDICA,
            palabras_clave_detectadas=detectadas_em,
            accion_recomendada=(
                "Llama YA al ECU 911 o acude a la emergencia más cercana. "
                "No esperes a calcular copagos — la atención debe ser inmediata."
            ),
            numero_emergencia="ECU 911",
            numeros_emergencia=["ECU 911"],
            detalle="Posibles síntomas de emergencia detectados; la prioridad es atención inmediata.",
        )

    return TriageResult(
        texto_evaluado=texto,
        tipo_urgencia=TipoUrgencia.SIN_URGENCIA,
        accion_recomendada="Continuar con el flujo normal de consulta.",
    )


def clasificar_sintoma(texto: str) -> ClasificacionSintomaResult:
    """Mapea texto libre a especialidades candidatas (case-insensitive, sin tildes)."""
    t = _normalizar(texto)
    data = _sintomas()
    candidatas: list[str] = []
    detectadas: list[str] = []

    for especialidad, palabras in data["especialidades"].items():
        for p in palabras:
            if _normalizar(p) in t:
                detectadas.append(p)
                if especialidad not in candidatas:
                    candidatas.append(especialidad)
                break

    if not candidatas:
        return ClasificacionSintomaResult(
            sintomas_detectados=[],
            especialidades_sugeridas=[],
            confianza=0.0,
            nota=(
                "No se identificó una especialidad clara. Pedir al paciente más detalle: "
                "duración, intensidad, ubicación del síntoma."
            ),
        )

    confianza = min(1.0, 0.4 + 0.2 * len(detectadas))
    return ClasificacionSintomaResult(
        sintomas_detectados=detectadas,
        especialidades_sugeridas=candidatas,
        confianza=confianza,
        nota=(
            "Si hay más de una candidata, preguntar para desambiguar."
            if len(candidatas) > 1
            else None
        ),
    )


def build_triage_response(triage: TriageResult) -> str:
    """Texto al usuario cuando se activa el atajo de triage (sin LLM)."""
    if triage.tipo_urgencia == TipoUrgencia.EMERGENCIA_MEDICA:
        return (
            "⚠️ Posible emergencia médica detectada.\n\n"
            f"{triage.accion_recomendada}\n\n"
            "No voy a calcular copagos ahora — la prioridad es tu salud. "
            "Cuando estés estable, podés volver a consultarme."
        )
    if triage.tipo_urgencia == TipoUrgencia.CRISIS_SALUD_MENTAL:
        return (
            "Lo que me contás es importante y quiero escucharte.\n\n"
            f"{triage.accion_recomendada}\n\n"
            f"{triage.detalle or ''}\n\n"
            "Estoy acá para vos. No estás solo/a."
        )
    return ""
