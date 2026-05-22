# CopagoBot Frontend

React 19 + TypeScript + Vite 8 + Tailwind v4 + shadcn/ui.

UI del estimador agentico de copago para hackIAthon Viamatica Ecuador (sponsor: Aseguradora del Sur).

## Stack

- **Vite 8** + **React 19** + **TypeScript estricto**
- **Tailwind CSS v4** (CSS-first, sin `tailwind.config.js`; tokens en `src/index.css`)
- **shadcn/ui** (componentes copiados en `src/components/ui/`)
- **TanStack Query v5** para server state, **Zustand v5** para client state
- **Axios** + **fetch** (ReadableStream para SSE)
- **Sonner** para toasts, **lucide-react** para iconos

## Scripts

```bash
npm install        # instalar deps
npm run dev        # vite en http://localhost:5173
npm run build      # tsc -b && vite build -> dist/
npm run preview    # servir el build
npm run lint       # eslint
```

## Variables de entorno

Copiar `env.example` a `.env` (o `.env.local`):

```
VITE_API_URL=http://localhost:8000
```

> Nota: el archivo de ejemplo se incluye como `env.example` (sin punto) por
> restricciones del entorno de creacion; al clonar, renombrarlo a
> `.env.example` y crear el `.env` real localmente.

## Estructura

```
src/
  components/
    ui/                shadcn (button, card, input, badge, avatar,
                       separator, skeleton, scroll-area, sonner,
                       drawer, tooltip)
    chat/              ChatMessage, ChatInput, ToolLog        [Fase 7]
    hospitales/        HospitalCard, ComparisonView,
                       CopayBreakdown                          [Fase 8]
    layout/            Header, Footer                          [Fase 8]
  hooks/               useChat, useAfiliado                    [Fase 7]
  stores/              chatStore, afiliadoStore                [Fase 7]
  lib/
    api/               client, chat, types
    utils.ts           cn helper
  pages/               Home.tsx
  App.tsx
  main.tsx
  index.css            Tailwind v4 + @theme tokens
```

Los archivos en `chat/`, `hospitales/`, `layout/`, `hooks/`, `stores/` son
**placeholders** (Fase 6 = setup); se implementan en Fase 7 y Fase 8.

## Convenciones

- TypeScript estricto. Sin `any`.
- Path alias `@/` -> `src/`.
- shadcn copiado, NUNCA importar de libreria externa.
- Tokens de color definidos solo en `src/index.css` (`@theme`).
