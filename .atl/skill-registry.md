# Skill Registry — hackiathon-copago

**Project**: CopagoBot — Estimador Agéntico de Copago y Cobertura (Reto 3 hackIAthon Viamatica)
**Stack**: Backend Python/FastAPI · Frontend Vite + React + TypeScript + Tailwind + shadcn/ui
**Generated**: 2026-05-22

---

## Active Stack Skills (resolved for this project)

### Backend (Python · FastAPI)

| Skill | Path | Trigger |
|-------|------|---------|
| be-pro | ~/.claude/skills/be-pro/SKILL.md | Orquestador backend FastAPI. Define arquitectura por capas (Router → Service → Engine/Repository), convenciones de nombres y enruta al skill correcto |
| be-fastapi-routing | ~/.claude/skills/be-fastapi-routing/SKILL.md | Diseño de rutas REST, routers, dependencias, contratos de respuesta, manejo de errores HTTP, OpenAPI |
| be-pydantic-schemas | ~/.claude/skills/be-pydantic-schemas/SKILL.md | Schemas Pydantic v2: request/response models, validación, serialización, aliases |
| be-services | ~/.claude/skills/be-services/SKILL.md | Capa de servicios: reglas de negocio, validaciones, autorización, orquestación |
| be-utils | ~/.claude/skills/be-utils/SKILL.md | Utilidades puras: datetime, strings, validación, archivos |
| be-security | ~/.claude/skills/be-security/SKILL.md | Hardening OWASP: validación input, rate limiting, headers, secretos |
| be-testing | ~/.claude/skills/be-testing/SKILL.md | Testing pytest async: unit, integration, fixtures, mocking (opcional para hackathon) |

### Frontend (Vite · React 19 · TypeScript · Tailwind v4 · shadcn/ui)

| Skill | Path | Trigger |
|-------|------|---------|
| fe-pro | ~/.claude/skills/fe-pro/SKILL.md | Orquestador frontend React 19 + TS. Define estructura, naming, RBAC, routing |
| fe-react-typescript | ~/.claude/skills/fe-react-typescript/SKILL.md | TypeScript avanzado: generics, conditional types, mapped types, type-safe patterns |
| fe-shadcn-ui | ~/.claude/skills/fe-shadcn-ui/SKILL.md | Setup shadcn/ui, componentes core (Button, Card, Badge, Avatar, Skeleton), temas, accesibilidad |
| fe-shadcn-forms | ~/.claude/skills/fe-shadcn-forms/SKILL.md | Formularios con shadcn + react-hook-form + zod (login, registro, CRUD, multi-step) |
| fe-shadcn-dialogs | ~/.claude/skills/fe-shadcn-dialogs/SKILL.md | Modals, side panels, overlays: confirmation dialogs, forms en modales, drawers |
| fe-tailwind | ~/.claude/skills/fe-tailwind/SKILL.md | Tailwind v4 CSS-first config, design tokens, component variants, dark mode |
| fe-tanstack-query | ~/.claude/skills/fe-tanstack-query/SKILL.md | Server state: setup, queries, mutations, cache, invalidación, error handling |
| fe-zustand | ~/.claude/skills/fe-zustand/SKILL.md | Client state: stores, persist/devtools middleware, integración con TanStack Query |
| fe-api-client | ~/.claude/skills/fe-api-client/SKILL.md | Type-safe REST integration con Axios + Hey API code generation. Backend expone camelCase |
| fe-error-handling | ~/.claude/skills/fe-error-handling/SKILL.md | Error boundaries, toast con Sonner, retry strategies, user-friendly messages |
| frontend-design | ~/.claude/skills/frontend-design/SKILL.md | Distinctive production-grade interfaces. Use cuando se pide construir componentes/páginas |
| fe-animations | ~/.claude/skills/fe-animations/SKILL.md | Motion y micro-interacciones, transiciones, reduced motion |
| fe-responsive | ~/.claude/skills/fe-responsive/SKILL.md | Mobile-first, container queries, fluid typography, CSS Grid |

### Cross-cutting / Workflow

| Skill | Path | Trigger |
|-------|------|---------|
| shared-datetime | ~/.claude/skills/shared-datetime/SKILL.md | Fechas en zona Ecuador (UTC-5), date-fns, formateo, validación |
| issue-creation | ~/.claude/skills/issue-creation/SKILL.md | Crear issues GitHub siguiendo issue-first |
| branch-pr | ~/.claude/skills/branch-pr/SKILL.md | Workflow PR siguiendo issue-first |

---

## Compact Rules (resumen para inyección en sub-agents)

### Backend FastAPI
- Arquitectura por capas: `Router → Service → Engine/Repository`
- Naming: dominio en español + técnico en inglés (ej: `class CalcularCopagoService`, `def get_plan`)
- Pydantic v2 con `model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)` para que el backend exponga camelCase al frontend
- Routers en `app/routers/`, servicios en `app/services/`, engines en `app/engines/`, schemas en `app/schemas/`
- Errores HTTP usando `HTTPException` con códigos correctos y `detail` consistente
- Validación en boundary (request models), no dentro del service
- Engines de aseguradora: heredan de `InsuranceEngine` ABC, registrados en `engines/registry.py`
- LLM providers: heredan de `LLMProvider` ABC, configurables por env var

### Frontend React + Vite
- Vite + React 19 + TypeScript estricto (no `any`)
- shadcn/ui copiado en `src/components/ui/`, NO importar de librería
- Tailwind v4 con `@theme` para tokens, dark mode con `class`
- TanStack Query para server state, Zustand para client state (afiliado activo, sesión)
- API client tipado: Hey API genera tipos desde OpenAPI del backend
- Error handling: `<ErrorBoundary>` global + toasts con Sonner
- Componentes: presentación pura (sin fetching) vs containers (con fetching)
- Accesibilidad: ARIA labels, focus management, keyboard navigation desde el inicio

### Convenciones del proyecto
- Comentarios en código: SOLO cuando el "por qué" no es obvio. Nunca explicar "qué hace"
- Commits: conventional commits, SIN co-authored-by ni atribuciones AI
- Idioma del código: dominio en español (`afiliado`, `copago`, `procedimiento`), técnico en inglés
- Datos demo claramente marcados como mock
- Disclaimer médico obligatorio en toda respuesta del agente

---

## NOT in scope (omitidos a propósito)

- **be-sqlalchemy-models, be-repository, be-alembic** — Sin base de datos en MVP. Datos en JSON.
- **be-auth, fe-auth** — Sin login real. Afiliado se identifica por ID demo.
- **fe-tanstack-router** — SPA simple de chat, no necesita router complejo.
- **fe-vitest, shared-playwright** — Sin tiempo para tests en hackathon de 1 día.
- **fe-recharts, fe-xyflow, fe-dnd-kit** — No hay charts ni drag-drop en el MVP.
- **go-testing** — No usamos Go.

---

## User Skills Index

Total available: 47 skills en `~/.claude/skills/`
Relevantes a este proyecto: 22 listadas arriba
