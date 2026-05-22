"""
app.py
------
Interfaz de chat (Streamlit) para CopagoBot.
Despliegue gratuito y publico en Streamlit Community Cloud.
"""

import streamlit as st
import agent

st.set_page_config(page_title="CopagoBot · Aseguradora del Sur", page_icon="🩺", layout="centered")

# --- API key: desde Secrets en Streamlit Cloud, o input manual para demo ---
api_key = st.secrets.get("OPENAI_API_KEY", "") if hasattr(st, "secrets") else ""

st.title("🩺 CopagoBot")
st.caption("Agente de estimación de copago y cobertura · hackIAthon")

with st.sidebar:
    st.subheader("Demo")
    if not api_key:
        api_key = st.text_input("OpenAI API Key", type="password",
                                help="En producción se configura en Secrets de Streamlit Cloud.")
    st.markdown("**IDs de afiliado de prueba:**")
    st.code("1234567890  → Esencial 30K\n0987654321  → Salud Total 50K\n1102030405  → Élite 150K")
    st.markdown("**Prueba a escribir:**")
    st.markdown("- _\"Me duele la rodilla hace una semana\"_\n"
                "- _\"Tengo cálculos en la vesícula y necesito operarme\"_\n"
                "- _\"Siento un dolor de pecho muy fuerte\"_ (emergencia)")
    st.divider()
    mostrar_tools = st.toggle("Mostrar herramientas invocadas", value=True)
    if st.button("🔄 Reiniciar conversación"):
        st.session_state.historial = []
        st.rerun()

if "historial" not in st.session_state:
    st.session_state.historial = []

# Render del historial
for m in st.session_state.historial:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# Entrada del usuario
prompt = st.chat_input("Cuéntame tu síntoma o pregunta...")
if prompt:
    if not api_key:
        st.error("Falta la API Key para ejecutar el agente.")
        st.stop()

    st.session_state.historial.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analizando..."):
            try:
                texto, log = agent.responder(st.session_state.historial, api_key)
            except Exception as e:  # noqa: BLE001
                texto, log = f"⚠️ Error al contactar el modelo: {e}", []
        st.markdown(texto)

        if mostrar_tools and log:
            with st.expander(f"🔧 {len(log)} herramienta(s) invocada(s) por el agente"):
                for paso in log:
                    st.markdown(f"**`{paso['herramienta']}`** — args: `{paso['args']}`")
                    st.json(paso["resultado"])

    st.session_state.historial.append({"role": "assistant", "content": texto})

st.divider()
st.caption("⚕️ Orientación informativa, no constituye diagnóstico médico. "
           "Datos y tarifas de demostración para el hackIAthon.")
