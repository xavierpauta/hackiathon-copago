# 🩺 CopagoBot — Estimador Agéntico de Copago y Cobertura

Agente de IA que ayuda a un paciente a entender, **antes de ir al médico**:
1. **A qué especialidad** corresponde su síntoma.
2. **Qué hospitales de la red** atienden esa especialidad.
3. **Cuánto le costaría** (su copago) en cada uno, y **cuál le conviene** económicamente.

> Reto #3 — hackIAthon (Viamatica). Orientación informativa, **no diagnóstico médico**.

## ¿Por qué es "agéntico" y no un chatbot?

El LLM no responde de memoria: **decide qué herramienta invocar** en cada paso y
encadena varias para resolver la consulta. La lógica de negocio (copagos, coberturas)
es **determinística** y vive en `tools.py`, así el modelo nunca inventa cifras.

```
Paciente → [evaluar_urgencia] → [clasificar_sintoma] → (pregunta de seguimiento)
        → [consultar_plan] → [comparar_hospitales] → recomendación + ahorro
```

### Herramientas del agente
| Herramienta | Qué hace |
|---|---|
| `evaluar_urgencia` | Detecta emergencias / crisis y frena el flujo de costos |
| `clasificar_sintoma` | Mapea texto libre → especialidad |
| `consultar_plan` | Reglas de la póliza (deducible, copagos, carencias, exclusiones) |
| `listar_hospitales` | Hospitales de la red por especialidad/ciudad |
| `calcular_copago` | Costo del paciente con desglose explicable |
| `comparar_hospitales` | Ordena hospitales por costo y calcula el ahorro |

## Arquitectura
```
app.py        → interfaz de chat (Streamlit)
agent.py      → system prompt + esquema de tools + loop de orquestación (LLM)
tools.py      → lógica de negocio determinística
data/*.json   → planes, hospitales, procedimientos, síntomas (datos mock)
```

## Correr localmente
```bash
pip install -r requirements.txt
mkdir -p .streamlit && cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# edita .streamlit/secrets.toml y pon tu OPENAI_API_KEY
streamlit run app.py
```

## Desplegar gratis (enlace público) en Streamlit Community Cloud
1. Sube este repo a **GitHub** (público).
2. Entra a **share.streamlit.io** → inicia sesión con GitHub → **Create app**.
3. Elige el repo, branch `main`, archivo `app.py`.
4. En **Advanced settings → Secrets**, pega:
   ```toml
   OPENAI_API_KEY = "sk-..."
   ```
5. **Deploy**. En ~2 min tendrás una URL pública `https://<algo>.streamlit.app`.

> La API key va SOLO en Secrets, nunca en el repo (`.gitignore` ya la excluye).

## IDs de afiliado de demostración
| ID | Plan | Características |
|---|---|---|
| `1234567890` | Esencial 30K | Deducible alto, copagos altos, carencias activas |
| `0987654321` | Salud Total 50K | Intermedio, deducible parcialmente consumido |
| `1102030405` | Élite 150K | Premium, copago hospitalario 0% |

## Notas de diseño / responsabilidad
- El agente **nunca diagnostica**; solo orienta especialidad y costo.
- **Banderas rojas** (dolor de pecho intenso, ACV, etc.) → redirige a emergencias / ECU 911.
- **Crisis de salud mental** → respuesta empática + ECU 911, sin cálculos.
- Datos y tarifas son **ficticios** para la demo; en producción se conectarían a la
  base real de la aseguradora (p. ej. Notion / API interna).
