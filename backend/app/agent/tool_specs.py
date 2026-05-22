"""Definiciones de las tools que el LLM puede invocar (JSON Schema neutral).

Estas specs viajan al LLM via `LLMProvider`; cada provider las traduce a su
formato concreto (OpenAI: function calling; Anthropic: tools/input_schema).

Tools de dominio (independientes del engine):
  - evaluar_urgencia
  - clasificar_sintoma

Tools de engine (requieren engine resuelto via id_afiliado):
  - consultar_plan
  - listar_hospitales
  - buscar_procedimiento
  - calcular_copago
  - comparar_hospitales
"""
from app.llm.base import ToolSpec

TOOL_SPECS: list[ToolSpec] = [
    ToolSpec(
        name="evaluar_urgencia",
        description=(
            "Evalúa si el texto del paciente describe una emergencia médica "
            "(dolor de pecho, ACV, sangrado masivo, dificultad para respirar) "
            "o crisis de salud mental (ideación suicida, autolesión). "
            "DEBE invocarse PRIMERO al leer cualquier síntoma del paciente."
        ),
        parameters={
            "type": "object",
            "properties": {
                "texto": {
                    "type": "string",
                    "description": "Texto crudo del paciente describiendo su situación.",
                },
            },
            "required": ["texto"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="clasificar_sintoma",
        description=(
            "Mapea un síntoma libre del paciente a una o más especialidades médicas "
            "candidatas y procedimientos típicos. Usar cuando el paciente describe "
            "un dolor o malestar pero no sabe a qué especialidad ir."
        ),
        parameters={
            "type": "object",
            "properties": {
                "texto": {
                    "type": "string",
                    "description": "Descripción del síntoma del paciente.",
                },
            },
            "required": ["texto"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="consultar_plan",
        description=(
            "Obtiene los datos del plan del afiliado: tipo de copago, deducible, "
            "carencias activas, exclusiones, cobertura fuera de red. REQUIERE el "
            "número de afiliado (10 dígitos)."
        ),
        parameters={
            "type": "object",
            "properties": {
                "id_afiliado": {
                    "type": "string",
                    "description": "Número de afiliado de 10 dígitos.",
                },
            },
            "required": ["id_afiliado"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="listar_hospitales",
        description=(
            "Lista hospitales de la red del afiliado que ofrecen una especialidad, "
            "opcionalmente filtrando por ciudad."
        ),
        parameters={
            "type": "object",
            "properties": {
                "especialidad": {
                    "type": "string",
                    "description": "Especialidad médica, ej: traumatologia, cardiologia.",
                },
                "ciudad": {
                    "type": "string",
                    "description": "Ciudad opcional, ej: Quito, Guayaquil, Cuenca.",
                },
            },
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="buscar_procedimiento",
        description=(
            "Resuelve texto libre del usuario a un código de procedimiento del "
            "catálogo (ej: 'resonancia de rodilla' -> 'rmn_rodilla'). Usar antes "
            "de calcular copago o comparar hospitales."
        ),
        parameters={
            "type": "object",
            "properties": {
                "codigo_o_alias": {
                    "type": "string",
                    "description": "Código o texto libre del procedimiento.",
                },
            },
            "required": ["codigo_o_alias"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="calcular_copago",
        description=(
            "Calcula el copago estimado para una combinación específica de "
            "afiliado + hospital + procedimiento, con desglose completo. "
            "JAMÁS inventes cifras: usa SIEMPRE esta tool para informar montos."
        ),
        parameters={
            "type": "object",
            "properties": {
                "id_afiliado": {
                    "type": "string",
                    "description": "Número de afiliado de 10 dígitos.",
                },
                "hospital_id": {
                    "type": "string",
                    "description": "ID del hospital, ej: alcivar_gye, kennedy_gye.",
                },
                "procedimiento_codigo": {
                    "type": "string",
                    "description": "Código del procedimiento del catálogo.",
                },
            },
            "required": ["id_afiliado", "hospital_id", "procedimiento_codigo"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="comparar_hospitales",
        description=(
            "Compara TODOS los hospitales de la red del afiliado para un "
            "procedimiento dado, ordenando por copago ascendente (más barato "
            "primero). Devuelve también el ahorro entre el más caro y el más "
            "económico. Usar siempre para recomendar el hospital más conveniente."
        ),
        parameters={
            "type": "object",
            "properties": {
                "id_afiliado": {
                    "type": "string",
                    "description": "Número de afiliado de 10 dígitos.",
                },
                "procedimiento_codigo": {
                    "type": "string",
                    "description": "Código del procedimiento.",
                },
                "ciudad": {
                    "type": "string",
                    "description": "Ciudad opcional para filtrar (Quito, Guayaquil, Cuenca).",
                },
            },
            "required": ["id_afiliado", "procedimiento_codigo"],
            "additionalProperties": False,
        },
    ),
]
