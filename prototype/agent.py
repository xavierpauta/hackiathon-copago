"""
agent.py
--------
Orquesta la conversación usando un LLM con "tool use" (function calling).
El LLM decide qué herramienta llamar; la lógica vive en tools.py.

Por defecto usa OpenAI (gpt-4o-mini). Para usar Anthropic Claude en su lugar,
ver el comentario al final del archivo.
"""

import json
from openai import OpenAI
import tools

MODELO = "gpt-4o-mini"

SYSTEM_PROMPT = """Eres "CopagoBot", el asistente virtual de Aseguradora del Sur.
Tu trabajo es ayudar a un paciente a entender su sintoma ANTES de ir al medico:
1) Identificas a que especialidad corresponde su sintoma.
2) Le dices que hospitales de la red atienden esa especialidad.
3) Calculas cuanto le costaria (su copago) en cada hospital y le recomiendas el mas economico.

REGLAS CRITICAS (obligatorias):
- NUNCA das un diagnostico medico. Solo orientas sobre la especialidad y el costo.
- SIEMPRE, en tu PRIMER turno tras leer un sintoma, llamas a la herramienta `evaluar_urgencia`.
  - Si es 'emergencia_medica': NO calcules copagos. Indica acudir a emergencias o llamar al ECU 911.
  - Si es 'crisis_salud_mental': responde con calma y empatia, sugiere contactar al ECU 911 o a una
    persona de confianza de inmediato. NO calcules copagos ni hagas preguntas de costos.
- Para conocer el plan necesitas el numero de afiliado. Si no lo tienes, pidelo amablemente.
- NUNCA inventes coberturas, tarifas ni copagos: esos valores SOLO vienen de las herramientas.
- Si `clasificar_sintoma` devuelve varias especialidades o ninguna, haz UNA pregunta de seguimiento
  para desambiguar (duracion, intensidad, ubicacion).
- Cuando muestres costos, presenta el desglose de forma clara y resalta el AHORRO entre hospitales.
- Cierra SIEMPRE recordando: "Esta es una orientacion informativa, no un diagnostico medico.
  Consulta con un profesional de la salud."
- Responde en espanol, con tono cercano y claro. Usa montos en USD.

IDs de afiliado de demostracion: 1234567890 (plan Esencial), 0987654321 (Salud Total), 1102030405 (Elite).
"""

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "evaluar_urgencia",
            "description": "Detecta banderas rojas de emergencia medica o crisis de salud mental. Llamar SIEMPRE primero al leer un sintoma.",
            "parameters": {
                "type": "object",
                "properties": {"texto": {"type": "string", "description": "El texto del paciente describiendo su situacion."}},
                "required": ["texto"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clasificar_sintoma",
            "description": "Mapea el sintoma en lenguaje natural a una o mas especialidades medicas candidatas.",
            "parameters": {
                "type": "object",
                "properties": {"texto": {"type": "string", "description": "Descripcion del sintoma del paciente."}},
                "required": ["texto"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_plan",
            "description": "Devuelve las reglas de la poliza de un afiliado (deducible, copagos, carencias, exclusiones).",
            "parameters": {
                "type": "object",
                "properties": {"id_afiliado": {"type": "string", "description": "Numero de afiliado de 10 digitos."}},
                "required": ["id_afiliado"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "listar_hospitales",
            "description": "Lista hospitales de la red que ofrecen una especialidad, opcionalmente filtrando por ciudad.",
            "parameters": {
                "type": "object",
                "properties": {
                    "especialidad": {"type": "string", "description": "Ej: cardiologia, traumatologia, ginecologia."},
                    "ciudad": {"type": "string", "description": "Ciudad opcional: Guayaquil o Quito."},
                },
                "required": ["especialidad"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calcular_copago",
            "description": "Calcula cuanto paga el paciente por un procedimiento en un hospital especifico, con desglose.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_afiliado": {"type": "string"},
                    "hospital_id": {"type": "string", "description": "id del hospital: alcivar, omni, kennedy, metropolitano, vozandes, delosvalles."},
                    "procedimiento": {"type": "string", "description": "codigo del procedimiento, ej: colecistectomia, consulta_cardiologia."},
                },
                "required": ["id_afiliado", "hospital_id", "procedimiento"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "comparar_hospitales",
            "description": "Calcula y ordena el copago del paciente en TODOS los hospitales que hacen un procedimiento, mostrando el ahorro. Usar para recomendar el mas economico.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_afiliado": {"type": "string"},
                    "procedimiento": {"type": "string"},
                    "ciudad": {"type": "string", "description": "Ciudad opcional para filtrar."},
                },
                "required": ["id_afiliado", "procedimiento"],
            },
        },
    },
]


def responder(historial, api_key):
    """
    historial: lista de dicts {"role": "user"/"assistant", "content": str}
    Devuelve (texto_respuesta, log_de_herramientas).
    """
    client = OpenAI(api_key=api_key)
    mensajes = [{"role": "system", "content": SYSTEM_PROMPT}] + historial
    log_herramientas = []

    for _ in range(8):  # tope de iteraciones para evitar loops infinitos
        resp = client.chat.completions.create(
            model=MODELO,
            messages=mensajes,
            tools=TOOLS_SCHEMA,
            temperature=0.2,
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            return msg.content, log_herramientas

        # Adjuntar la decision del asistente (con las tool calls) al hilo
        mensajes.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
        })

        # Ejecutar cada herramienta solicitada
        for tc in msg.tool_calls:
            nombre = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
                resultado = tools.DISPATCH[nombre](**args)
            except Exception as e:  # noqa: BLE001
                resultado = {"error": f"Fallo al ejecutar {nombre}: {e}"}

            log_herramientas.append({"herramienta": nombre, "args": args, "resultado": resultado})
            mensajes.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(resultado, ensure_ascii=False),
            })

    return ("Disculpa, no pude completar la consulta. Intenta reformular tu pregunta.",
            log_herramientas)


# -----------------------------------------------------------------------------
# ¿Prefieren Anthropic Claude? Reemplacen la funcion `responder` por el SDK
# `anthropic` (client.messages.create) usando el mismo SYSTEM_PROMPT y traduciendo
# TOOLS_SCHEMA al formato de Claude (input_schema en vez de parameters). El loop
# de tool use es analogo. La logica de tools.py NO cambia.
# -----------------------------------------------------------------------------
