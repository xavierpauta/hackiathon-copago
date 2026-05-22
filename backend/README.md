# CopagoBot Backend

API FastAPI para el asistente conversacional de copago (hackIAthon Viamatica Ecuador 2026).

## Stack

- Python 3.12 + FastAPI + Pydantic v2
- Arquitectura pluggable: `InsuranceEngine` ABC + 2 implementaciones (Aseguradora del Sur, Salud Esperanza)
- LLM provider abstraído: OpenAI (gpt-4o-mini) + Anthropic stub
- Datos en JSON (sin DB), cargados al startup

## Levantar local

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .

cp .env.example .env
# editar .env con OPENAI_API_KEY

uvicorn app.main:app --reload --port 8000
```

Verificación rápida:

```bash
curl -s http://localhost:8000/api/health | python3 -m json.tool
```

## Estructura

```
app/
├── api/        # Routers FastAPI (chat, affiliates, catalog, health, errors)
├── domain/     # Pydantic models, exceptions, triage puro
├── engines/    # InsuranceEngine ABC + del_sur + salud_esperanza + registry
├── data/       # JSONs de planes/hospitales/procedimientos por aseguradora
└── main.py     # FastAPI app, CORS, lifespan, exception handlers
```

## Deploy Railway

```bash
railway login
railway init
railway up
```

Variables a setear en Railway:
- `OPENAI_API_KEY` (obligatorio)
- `LLM_PROVIDER=openai`
- `CORS_ORIGINS=https://<vercel-domain>`
