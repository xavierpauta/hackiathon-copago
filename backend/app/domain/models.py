"""Modelos de dominio Pydantic v2. Todos exponen camelCase via alias_generator."""
from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel


_BASE_CONFIG = ConfigDict(
    alias_generator=to_camel,
    populate_by_name=True,
    from_attributes=True,
)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------
class Tier(StrEnum):
    PREFERENTE = "preferente"
    PARTICIPANTE = "participante"
    FUERA_DE_RED = "fuera_de_red"


class TipoCopago(StrEnum):
    PORCENTUAL = "porcentual"
    FIJO = "fijo"


class TipoAtencion(StrEnum):
    AMBULATORIO = "ambulatorio"
    HOSPITALARIO = "hospitalario"


class TipoUrgencia(StrEnum):
    SIN_URGENCIA = "sin_urgencia"
    EMERGENCIA_MEDICA = "emergencia_medica"
    CRISIS_SALUD_MENTAL = "crisis_salud_mental"


class NoCubiertoMotivo(StrEnum):
    EXCLUSION = "exclusion"
    CARENCIA = "carencia"
    FUERA_DE_RED = "fuera_de_red"
    DEDUCIBLE_INSUFICIENTE = "deducible_insuficiente"
    COSTO_INVALIDO = "costo_invalido"
    ERROR_CALCULO = "error_calculo"
    HOSPITAL_NO_OFRECE = "hospital_no_ofrece"


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class StreamEventType(StrEnum):
    TOKEN = "token"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    BRANDING = "branding"
    DONE = "done"
    ERROR = "error"


# ---------------------------------------------------------------------------
# Branding
# ---------------------------------------------------------------------------
class Branding(BaseModel):
    model_config = _BASE_CONFIG

    aseguradora_codigo: str
    aseguradora_nombre: str
    slogan: str | None = None
    color_primario: str = "#0F4C81"
    color_acento: str = "#F58220"
    logo_url: str | None = None


# ---------------------------------------------------------------------------
# Plan + Afiliado
# ---------------------------------------------------------------------------
class Plan(BaseModel):
    model_config = _BASE_CONFIG

    plan_codigo: str
    plan_nombre: str
    aseguradora_codigo: str
    tipo_copago: TipoCopago

    # porcentual
    suma_asegurada: float | None = None
    deducible_anual: float | None = None
    deducible_consumido: float | None = None
    copago_ambulatorio_pct: float | None = None
    copago_hospitalario_pct: float | None = None
    tope_copago_hospitalario: float | None = None

    # fijo
    copagos_fijos: dict[str, float] | None = None

    # común
    ajuste_tier_participante: float = 1.5
    cobertura_fuera_de_red_pct: float = 0.0
    carencias: dict[str, str] = Field(default_factory=dict)
    exclusiones: list[str] = Field(default_factory=list)
    preexistencias: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate_por_tipo(self) -> "Plan":
        if self.tipo_copago == TipoCopago.PORCENTUAL:
            faltantes = []
            if self.deducible_anual is None:
                faltantes.append("deducible_anual")
            if self.copago_hospitalario_pct is None:
                faltantes.append("copago_hospitalario_pct")
            if self.copago_ambulatorio_pct is None:
                faltantes.append("copago_ambulatorio_pct")
            if faltantes:
                raise ValueError(
                    f"Plan porcentual requiere campos: {', '.join(faltantes)}"
                )
        elif self.tipo_copago == TipoCopago.FIJO:
            if not self.copagos_fijos:
                raise ValueError("Plan fijo requiere copagos_fijos no vacío")
        return self


class Afiliado(BaseModel):
    model_config = _BASE_CONFIG

    id_afiliado: str
    titular: str
    fecha_nacimiento: date | None = None
    fecha_inicio_vigencia: date | None = None
    ciudad: str | None = None
    plan: Plan
    aseguradora_codigo: str
    metadata: dict = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Hospital + Procedimiento
# ---------------------------------------------------------------------------
class Hospital(BaseModel):
    model_config = _BASE_CONFIG

    id: str
    nombre: str
    ciudad: str
    direccion: str | None = None
    telefono: str | None = None
    tier_red: Tier
    especialidades: list[str]
    tarifas: dict[str, float] = Field(default_factory=dict)
    tiene_emergencia_24h: bool = True
    acepta_iess: bool = False


class Procedimiento(BaseModel):
    model_config = _BASE_CONFIG

    codigo: str
    nombre: str
    especialidad: str
    tipo: TipoAtencion
    sinonimos: list[str] = Field(default_factory=list)
    requiere_carencia: str | None = None


# ---------------------------------------------------------------------------
# CopagoBreakdown / NoCubierto / Comparacion
# ---------------------------------------------------------------------------
class CopagoBreakdown(BaseModel):
    model_config = _BASE_CONFIG

    cubierto: Literal[True] = True
    afiliado_id: str
    hospital_id: str
    hospital_nombre: str
    procedimiento_codigo: str
    procedimiento_nombre: str
    tipo_copago_aplicado: TipoCopago
    tier_aplicado: Tier
    tarifa_hospital: float

    # porcentual
    deducible_pendiente: float | None = None
    deducible_aplicado: float | None = None
    porcentaje_copago: float | None = None
    tope_aplicado: bool = False
    monto_tope: float | None = None

    # fijo
    copago_fijo_base: float | None = None
    ajuste_por_tier: float | None = None

    # común
    copago_estimado: float
    cubierto_por_seguro: float
    ahorro_vs_sin_seguro: float
    advertencias: list[str] = Field(default_factory=list)
    disclaimer: str = "Estimación referencial; el copago real puede variar."


class NoCubiertoResult(BaseModel):
    model_config = _BASE_CONFIG

    cubierto: Literal[False] = False
    afiliado_id: str
    procedimiento_codigo: str
    hospital_id: str | None = None
    motivo: NoCubiertoMotivo
    detalle: str
    sugerencia: str | None = None
    costo_total_paciente: float | None = None


CopagoResult = Annotated[CopagoBreakdown | NoCubiertoResult, Field(discriminator="cubierto")]


class ComparacionItem(BaseModel):
    model_config = _BASE_CONFIG

    hospital: Hospital
    resultado: CopagoBreakdown | NoCubiertoResult
    posicion: int


class ComparacionResult(BaseModel):
    model_config = _BASE_CONFIG

    afiliado_id: str
    procedimiento_codigo: str
    procedimiento_nombre: str
    ciudad_filtro: str | None = None
    items: list[ComparacionItem]
    total_evaluados: int
    sin_red_disponibles: int = 0
    hospital_mas_economico: str | None = None
    ahorro_vs_mas_caro: float | None = None
    nota: str | None = None


# ---------------------------------------------------------------------------
# Triage
# ---------------------------------------------------------------------------
class TriageResult(BaseModel):
    model_config = _BASE_CONFIG

    texto_evaluado: str
    tipo_urgencia: TipoUrgencia
    palabras_clave_detectadas: list[str] = Field(default_factory=list)
    accion_recomendada: str
    numero_emergencia: str | None = None
    numeros_emergencia: list[str] = Field(default_factory=list)
    detalle: str | None = None
    horario_atencion: str | None = None
    fallback_24h: str | None = None


class ClasificacionSintomaResult(BaseModel):
    model_config = _BASE_CONFIG

    sintomas_detectados: list[str] = Field(default_factory=list)
    especialidades_sugeridas: list[str] = Field(default_factory=list)
    procedimientos_sugeridos: list[str] = Field(default_factory=list)
    confianza: float = 0.0
    nota: str | None = None


# ---------------------------------------------------------------------------
# Mensajes / Chat / Stream
# ---------------------------------------------------------------------------
class ToolCallRequest(BaseModel):
    model_config = _BASE_CONFIG

    id: str
    name: str
    arguments: dict


class ToolCallResult(BaseModel):
    model_config = _BASE_CONFIG

    tool_call_id: str
    name: str
    result: dict


class Message(BaseModel):
    model_config = _BASE_CONFIG

    role: MessageRole
    content: str | None = None
    tool_calls: list[ToolCallRequest] = Field(default_factory=list)
    tool_results: list[ToolCallResult] = Field(default_factory=list)


class ToolCallLog(BaseModel):
    model_config = _BASE_CONFIG

    name: str
    arguments: dict
    result: dict | list | str | int | float | bool | None = None
    duration_ms: int = 0


class ChatRequest(BaseModel):
    model_config = _BASE_CONFIG

    id_afiliado: str | None = None
    messages: list[Message]
    cliente_metadata: dict = Field(default_factory=dict)


class ChatResponse(BaseModel):
    model_config = _BASE_CONFIG

    assistant_message: str
    branding: Branding | None = None
    tool_calls_log: list[ToolCallLog] = Field(default_factory=list)
    triage: TriageResult | None = None
    fallback_no_stream: bool = False
    iteraciones: int = 0


class StreamEvent(BaseModel):
    model_config = _BASE_CONFIG

    type: StreamEventType
    data: dict
    timestamp_ms: int | None = None


# ---------------------------------------------------------------------------
# Error response
# ---------------------------------------------------------------------------
class ErrorResponse(BaseModel):
    model_config = _BASE_CONFIG

    error: str
    message: str
    details: dict = Field(default_factory=dict)
    request_id: str | None = None
