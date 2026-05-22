# CopagoBot — Estimador Agéntico de Copago y Cobertura

> Reto 3 — hackIAthon Viamatica. **Orientación informativa, no constituye diagnóstico médico.**

Agente conversacional que ayuda al paciente a entender su beneficio **antes** de la consulta médica:

1. Recibe el síntoma en lenguaje natural.
2. Sugiere la especialidad y filtra urgencias / crisis de salud mental.
3. Cruza con su plan de seguro (deducible, copago, exclusiones, carencias, tier de red).
4. Calcula su copago en cada hospital de la red y recomienda el más económico.

## ¿Por qué "agéntico"?

El LLM **no responde de memoria**: decide qué herramienta invocar en cada paso y encadena varias para resolver la consulta. La lógica de negocio (copagos, coberturas) es **determinística** y vive en `engines/`, así el modelo nunca inventa cifras.

```
Paciente
   │
   ▼
[ evaluar_urgencia ]  ── crisis ──▶ ECU 911 / 171 opción 6 (sin cálculos)
   │
   ▼
[ clasificar_sintoma ] ── ambiguo ──▶ pregunta de seguimiento
   │
   ▼
[ resolve_engine(id_afiliado) ]
   │
   ▼
[ consultar_plan ] → [ listar_hospitales ] → [ calcular_copago ] → [ comparar_hospitales ]
   │
   ▼
Recomendación + breakdown + ahorro
```

## Arquitectura

```
hackiathon-copago/
├── backend/                  FastAPI + Pydantic v2 + OpenAI/Anthropic
│   └── app/
│       ├── api/              Routers REST (chat no-stream + chat/stream SSE)
│       ├── agent/            AgentRunner + tool dispatch + prompts
│       ├── llm/              LLMProvider ABC + OpenAI/Anthropic providers
│       ├── engines/          InsuranceEngine ABC + implementaciones por aseguradora
│       ├── domain/           Modelos Pydantic + triage (puro)
│       └── data/             JSONs por aseguradora
├── frontend/                 Vite + React 19 + TS + Tailwind v4 + shadcn/ui
│   └── src/
│       ├── components/       chat/, hospitales/, ui/ (shadcn)
│       ├── hooks/            useChat (SSE), useAfiliado
│       ├── stores/           Zustand (chat, afiliado persist)
│       └── lib/api/          API client tipado
└── prototype/                Versión Streamlit inicial (referencia)
```

### Dos abstracciones core

- **`InsuranceEngine` (ABC)** → cada aseguradora implementa esta interface. Agregar una nueva = crear un engine + datos JSON. El agente, las rutas y el frontend no se tocan.
- **`LLMProvider` (ABC)** → OpenAI y Anthropic intercambiables vía variable de entorno. El runner es agnóstico del proveedor.

### Engines implementados

| Engine | Modelo de copago | Tier de red | Cobertura geográfica |
|---|---|---|---|
| Aseguradora del Sur | Porcentual (deducible + %) | preferente / participante | Guayaquil, Quito |
| Salud Esperanza (ficticia) | Fijo (USD por acto) | preferente / participante | Guayaquil, Quito, Cuenca |

## Stack técnico

**Backend**: Python 3.12, FastAPI, Pydantic v2, OpenAI SDK, Anthropic SDK (stub).
**Frontend**: Vite, React 19, TypeScript, Tailwind v4, shadcn/ui, TanStack Query, Zustand.
**Datos**: JSON files namespaceados por aseguradora.
**Deploy**: backend en Railway, frontend en Vercel.

## Correr localmente

### Backend
```bash
cd backend
python -m venv .venv
.venv/bin/pip install -e .
cp .env.example .env  # poné tu OPENAI_API_KEY
.venv/bin/uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env  # VITE_API_URL=http://localhost:8000
npm run dev
```

## IDs de afiliado para demo

| ID | Aseguradora | Plan | Características |
|---|---|---|---|
| `1234567890` | Aseguradora del Sur | Esencial 30K | Deducible alto, carencia maternidad activa |
| `0987654321` | Aseguradora del Sur | Salud Total 50K | Intermedio |
| `1102030405` | Aseguradora del Sur | Élite 150K | Premium, copago hospitalario 0% |
| `5555000001` | Salud Esperanza | Familiar | Copago fijo $12 por consulta |
| `5555000002` | Salud Esperanza | Premium | Copago fijo $6 por consulta |

## Sponsors hackIAthon

Aseguradora del Sur · Notion · AWS · Aranas · TD Synnex · CityTech

## Notas de diseño / responsabilidad

- El agente **nunca diagnostica**; solo orienta especialidad y costo.
- **Banderas rojas** (dolor de pecho intenso, ACV, etc.) → redirige a emergencias / ECU 911.
- **Crisis de salud mental** → respuesta empática + ECU 911 + **171 opción 6** (MSP Ecuador), sin cálculos.
- Datos y tarifas son **ficticios** para la demo; en producción se conectarían a la base real de cada aseguradora.
- Todas las respuestas que mencionen copago incluyen disclaimer médico obligatorio.

## Documentación adicional

- Arquitectura técnica detallada: persistida en engram (`sdd/copagobot-mvp-pluggable/design`).
- Specifications con scenarios Gherkin: `sdd/copagobot-mvp-pluggable/spec`.
- Plan de tareas y critical path: `sdd/copagobot-mvp-pluggable/tasks`.
