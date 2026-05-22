"""
tools.py
--------
Herramientas determinísticas que el agente de IA puede invocar.
La LÓGICA DE NEGOCIO vive aquí (no en el LLM) para evitar que el modelo
"invente" coberturas o copagos. El LLM solo orquesta y conversa.
"""

import json
import os
import unicodedata
from datetime import date

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def _load(nombre):
    with open(os.path.join(DATA_DIR, nombre), "r", encoding="utf-8") as f:
        return json.load(f)


PLANES = _load("planes.json")
HOSPITALES = _load("hospitales.json")
PROCEDIMIENTOS = _load("procedimientos.json")
SINTOMAS = _load("sintomas.json")


def _normalizar(texto: str) -> str:
    """Minúsculas y sin tildes para comparar texto libre."""
    texto = texto.lower().strip()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


# ---------------------------------------------------------------------------
# 1. EVALUAR URGENCIA  (se llama SIEMPRE primero)
# ---------------------------------------------------------------------------
def evaluar_urgencia(texto: str) -> dict:
    """Detecta banderas rojas que requieren emergencia o ayuda de crisis."""
    t = _normalizar(texto)

    for frase in SINTOMAS["salud_mental"]:
        if _normalizar(frase) in t:
            return {
                "tipo": "crisis_salud_mental",
                "accion": "Responder con empatia, NO calcular copagos. "
                          "Sugerir contactar al ECU 911 o a una persona de confianza de inmediato.",
            }

    coincidencias = [f for f in SINTOMAS["emergencia"] if _normalizar(f) in t]
    if coincidencias:
        return {
            "tipo": "emergencia_medica",
            "coincidencias": coincidencias,
            "accion": "NO calcular copagos. Indicar al paciente acudir a la emergencia "
                      "mas cercana o llamar al ECU 911 inmediatamente.",
        }

    return {"tipo": "sin_urgencia", "accion": "Continuar con el flujo normal."}


# ---------------------------------------------------------------------------
# 2. CLASIFICAR SÍNTOMA -> ESPECIALIDAD
# ---------------------------------------------------------------------------
def clasificar_sintoma(texto: str) -> dict:
    """Mapea texto libre del paciente a una o más especialidades candidatas."""
    t = _normalizar(texto)
    candidatas = []
    for especialidad, palabras in SINTOMAS["especialidades"].items():
        for p in palabras:
            if _normalizar(p) in t:
                candidatas.append(especialidad)
                break

    if not candidatas:
        return {
            "especialidades_candidatas": [],
            "nota": "No se identifico una especialidad clara. Hacer una pregunta de "
                    "seguimiento al paciente (duracion, intensidad, ubicacion del sintoma).",
        }

    return {
        "especialidades_candidatas": candidatas,
        "nota": "Si hay mas de una candidata, preguntar al paciente para desambiguar.",
    }


# ---------------------------------------------------------------------------
# 3. CONSULTAR PLAN DEL PACIENTE
# ---------------------------------------------------------------------------
def consultar_plan(id_afiliado: str) -> dict:
    """Devuelve las reglas de la poliza del afiliado."""
    plan = PLANES.get(str(id_afiliado).strip())
    if not plan:
        return {"error": f"No se encontro un afiliado con ID '{id_afiliado}'. "
                         "Pedir al paciente que verifique su numero de afiliado."}
    return plan


# ---------------------------------------------------------------------------
# 4. LISTAR HOSPITALES DE LA RED POR ESPECIALIDAD
# ---------------------------------------------------------------------------
def listar_hospitales(especialidad: str, ciudad: str = "") -> dict:
    """Lista hospitales de la red que ofrecen la especialidad (opcionalmente por ciudad)."""
    esp = _normalizar(especialidad)
    ciudad_n = _normalizar(ciudad) if ciudad else ""
    resultado = []
    for h in HOSPITALES.values():
        if esp in [_normalizar(e) for e in h["especialidades"]]:
            if ciudad_n and _normalizar(h["ciudad"]) != ciudad_n:
                continue
            resultado.append({
                "id": h["id"], "nombre": h["nombre"],
                "ciudad": h["ciudad"], "tier": h["tier"],
            })
    if not resultado:
        return {"hospitales": [], "nota": "Ningun hospital de la red ofrece esa especialidad "
                                          "en la ciudad indicada. Probar sin filtrar ciudad."}
    return {"hospitales": resultado}


# ---------------------------------------------------------------------------
# 5. CALCULAR COPAGO  (núcleo del valor)
# ---------------------------------------------------------------------------
def calcular_copago(id_afiliado: str, hospital_id: str, procedimiento: str) -> dict:
    """Calcula el costo final que paga el paciente, con desglose explicable."""
    plan = PLANES.get(str(id_afiliado).strip())
    hospital = HOSPITALES.get(hospital_id.strip())
    proc = PROCEDIMIENTOS.get(procedimiento.strip())

    if not plan:
        return {"error": f"Afiliado '{id_afiliado}' no encontrado."}
    if not hospital:
        return {"error": f"Hospital '{hospital_id}' no encontrado."}
    if not proc:
        return {"error": f"Procedimiento '{procedimiento}' no encontrado."}

    if procedimiento not in hospital["tarifas"]:
        return {"error": f"{hospital['nombre']} no realiza '{proc['nombre']}'."}

    # Exclusiones
    if procedimiento in plan["exclusiones"] or proc["especialidad"] in plan["exclusiones"]:
        return {
            "cubierto": False,
            "motivo": f"'{proc['nombre']}' esta EXCLUIDO de la cobertura del plan {plan['plan']}.",
            "costo_total_paciente": hospital["tarifas"][procedimiento],
        }

    # Carencias
    carencia_msg = None
    hoy = date.today()
    for clave, fecha_str in plan.get("carencias", {}).items():
        if clave in procedimiento or clave in proc["especialidad"]:
            fin = date.fromisoformat(fecha_str)
            if hoy < fin:
                carencia_msg = (f"Carencia activa para '{clave}' hasta {fecha_str}. "
                                f"El procedimiento aun NO esta cubierto.")

    tarifa = hospital["tarifas"][procedimiento]
    es_hospitalario = proc["tipo"] == "hospitalario"

    # Paso 1: deducible anual pendiente
    deducible_restante = max(0, plan["deducible_anual"] - plan["deducible_consumido"])
    pago_deducible = min(deducible_restante, tarifa)
    base_copago = tarifa - pago_deducible

    # Paso 2: porcentaje de copago sobre el resto
    pct = plan["copago_hospitalario_pct"] if es_hospitalario else plan["copago_ambulatorio_pct"]
    copago_pct = round(base_copago * pct / 100, 2)

    # Paso 3: tope de copago hospitalario
    tope_aplicado = False
    if es_hospitalario and copago_pct > plan["tope_copago_hospitalario"]:
        copago_pct = plan["tope_copago_hospitalario"]
        tope_aplicado = True

    total_paciente = round(pago_deducible + copago_pct, 2)
    cubierto_seguro = round(tarifa - total_paciente, 2)

    return {
        "cubierto": carencia_msg is None,
        "carencia": carencia_msg,
        "hospital": hospital["nombre"],
        "ciudad": hospital["ciudad"],
        "procedimiento": proc["nombre"],
        "tipo_atencion": proc["tipo"],
        "tarifa_total": tarifa,
        "desglose": {
            "deducible_pendiente_pagado": pago_deducible,
            "porcentaje_copago": f"{pct}%",
            "copago_sobre_resto": copago_pct,
            "tope_copago_aplicado": tope_aplicado,
        },
        "total_que_paga_paciente": total_paciente,
        "cubre_el_seguro": cubierto_seguro,
    }


# ---------------------------------------------------------------------------
# 6. COMPARAR HOSPITALES  (para mostrar el "cuánto ahorras")
# ---------------------------------------------------------------------------
def comparar_hospitales(id_afiliado: str, procedimiento: str, ciudad: str = "") -> dict:
    """Calcula el copago en todos los hospitales que hacen el procedimiento y los ordena."""
    proc = PROCEDIMIENTOS.get(procedimiento.strip())
    if not proc:
        return {"error": f"Procedimiento '{procedimiento}' no encontrado."}

    ciudad_n = _normalizar(ciudad) if ciudad else ""
    opciones = []
    for h in HOSPITALES.values():
        if procedimiento not in h["tarifas"]:
            continue
        if ciudad_n and _normalizar(h["ciudad"]) != ciudad_n:
            continue
        r = calcular_copago(id_afiliado, h["id"], procedimiento)
        if "error" in r:
            continue
        opciones.append({
            "hospital": h["nombre"], "ciudad": h["ciudad"], "tier": h["tier"],
            "tarifa_total": r.get("tarifa_total"),
            "total_que_paga_paciente": r.get("total_que_paga_paciente"),
            "cubierto": r.get("cubierto"),
        })

    if not opciones:
        return {"opciones": [], "nota": "No hay hospitales con ese procedimiento."}

    opciones.sort(key=lambda x: (x["total_que_paga_paciente"] is None,
                                 x["total_que_paga_paciente"]))
    ahorro = None
    validas = [o for o in opciones if o["total_que_paga_paciente"] is not None]
    if len(validas) >= 2:
        ahorro = round(validas[-1]["total_que_paga_paciente"]
                       - validas[0]["total_que_paga_paciente"], 2)

    return {
        "procedimiento": proc["nombre"],
        "opciones_ordenadas_por_costo": opciones,
        "mas_economico": validas[0]["hospital"] if validas else None,
        "ahorro_vs_mas_caro": ahorro,
    }


# ---------------------------------------------------------------------------
# Registro de herramientas (dispatch)
# ---------------------------------------------------------------------------
DISPATCH = {
    "evaluar_urgencia": evaluar_urgencia,
    "clasificar_sintoma": clasificar_sintoma,
    "consultar_plan": consultar_plan,
    "listar_hospitales": listar_hospitales,
    "calcular_copago": calcular_copago,
    "comparar_hospitales": comparar_hospitales,
}
