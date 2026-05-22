# Deploy — CopagoBot

Guía paso a paso para deployar el demo en producción.

**Arquitectura del deploy**:
- **Backend** (FastAPI) → Railway. URL pública `https://copagobot-backend.up.railway.app`
- **Frontend** (Vite SPA) → Vercel. URL pública `https://copagobot.vercel.app`

## Prerrequisitos

- Cuenta en [Railway](https://railway.app) (free tier alcanza).
- Cuenta en [Vercel](https://vercel.com) (hobby alcanza).
- Repositorio público en GitHub.
- API key de OpenAI con créditos.

## 1. Backend en Railway

### Paso 1.1 — Subir repo a GitHub

```bash
git remote add origin https://github.com/<tu-usuario>/hackiathon-copago.git
git push -u origin main
```

### Paso 1.2 — Crear servicio en Railway

1. Railway dashboard → **New Project** → **Deploy from GitHub repo**.
2. Seleccionar el repo `hackiathon-copago`.
3. Railway detecta el `Procfile` y `railway.json`. Si pregunta el root path: **`backend`**.
4. **Settings → Root Directory**: `backend`
5. **Settings → Build**: `NIXPACKS` (default).

### Paso 1.3 — Variables de entorno (CRÍTICO)

En Railway dashboard → tu servicio → **Variables**:

| Variable | Valor | Notas |
|---|---|---|
| `OPENAI_API_KEY` | `sk-proj-...` | Tu key de OpenAI |
| `LLM_PROVIDER` | `openai` | Default. No es obligatorio. |
| `LLM_MODEL` | `gpt-4o-mini` | Default. |
| `CORS_ORIGINS` | `https://<tu-vercel-url>.vercel.app,http://localhost:5173` | **Reemplazar después del paso 2** |

Railway autoinyecta `PORT` — no la setees vos.

### Paso 1.4 — Verificar

Una vez deployado:

```bash
curl https://<tu-railway-url>.up.railway.app/api/health
# Debe responder: {"status":"ok","provider":"openai","engines":["del_sur","salud_esperanza"]}

curl https://<tu-railway-url>.up.railway.app/api/affiliates/1234567890 | jq
# Debe responder con afiliado María Andrade
```

Si `/api/health` da 502 → revisar logs en Railway. Causa común: `OPENAI_API_KEY` no seteado al boot.

## 2. Frontend en Vercel

### Paso 2.1 — Crear proyecto en Vercel

1. Vercel dashboard → **Add New** → **Project**.
2. **Import Git Repository** → seleccionar `hackiathon-copago`.
3. **Framework Preset**: Vite (autodetectado).
4. **Root Directory**: `frontend` (importante).
5. Build settings default: `npm run build` → `dist/`.

### Paso 2.2 — Variable de entorno

En Vercel → tu proyecto → **Settings → Environment Variables**:

| Variable | Valor |
|---|---|
| `VITE_API_URL` | `https://<tu-railway-url>.up.railway.app` |

### Paso 2.3 — Deploy

Click **Deploy**. Vercel tarda 1-2 min.

URL pública: `https://<algo>.vercel.app` o el dominio que asigne.

### Paso 2.4 — Volver a Railway para actualizar CORS

Tras saber la URL de Vercel, volver a Railway → tu servicio → **Variables** y actualizar:

```
CORS_ORIGINS=https://<tu-vercel-url>.vercel.app,http://localhost:5173
```

Railway redeployea automáticamente. Esperar ~30s.

### Paso 2.5 — Verificar end-to-end

Abrir la URL de Vercel en el navegador. Probar:

1. **Sin afiliado**: clickear "Dolor de pecho fuerte (emergencia)" → debe aparecer banner rojo de emergencia con ECU 911. Esto NO usa OpenAI (triage shortcut), valida la conexión backend.
2. **Con afiliado**: clickear el ID `1234567890` en la sidebar → carga el plan en el panel. Luego: "Me duele la rodilla hace una semana" → el LLM clasifica como traumatología y compara hospitales.
3. **Crisis salud mental**: escribir "no aguanto más, quiero hacerme daño" → debe mostrar 171 opción 6 + ECU 911.

## 3. Troubleshooting

### "CORS error" en el browser

→ `CORS_ORIGINS` en Railway no incluye la URL exacta de Vercel (sin `/` al final).

### "LLM_API_KEY_MISSING" 502

→ Falta `OPENAI_API_KEY` en Railway. Setear y redeployar.

### Frontend dice "No se pudo conectar al servidor"

→ `VITE_API_URL` en Vercel está mal o backend está caído. Probar el `/api/health` directo.

### El demo tarda >15s

→ Cold start de Railway. Hacer un `curl /api/health` 30s antes del demo para pre-warm.

### El LLM responde lento

→ gpt-4o-mini está caído o lento. Plan B: cambiar `LLM_MODEL` a `gpt-4o` (más caro pero más rápido).

## 4. URLs públicas finales (rellenar tras deploy)

- **Backend**: `https://_______________.up.railway.app`
- **Frontend (entregable)**: `https://_______________.vercel.app`
- **Repo (entregable)**: `https://github.com/_______________`

Estos tres se envían a `hackiathon@viamatica.com`.
