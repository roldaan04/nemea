# Panel de revisión (`apps/admin`)

Web interna para que el equipo valide o rechace los intentos con vídeo. Consume la **misma API**
(`/admin/*`) que el resto del producto. Diseño y seguridad: [ADR 0012](../../docs/adr/0012-panel-de-revision-y-seguridad-admin.md).

Stack: Vite + React 19 + TypeScript strict + React Router + TanStack Query + Supabase Auth.
Cliente tipado generado del OpenAPI de la API (`npm run api:types`).

## Puesta en marcha

1. **Supabase:** activa el MFA TOTP (Authentication → Multi-Factor → TOTP). Sin él nadie puede
   revisar: la API exige `aal2`.
2. **API:** aplica las migraciones (`uv run alembic upgrade head`, incluye la 0012) y añade
   `http://localhost:5173` a `CORS_ORIGINS` en `apps/api/.env`.
3. **Rol:** da permiso a tu usuario desde la API:
   `uv run python -m app.scripts.review grant <user_id> validator` (o `admin`).
4. **Panel:** copia `.env.example` a `.env` con la URL de la API, la URL de Supabase y la clave
   **publicable** (`sb_publishable_…`). Nunca la secreta: todo `VITE_*` acaba en el navegador, y el
   panel se niega a arrancar si detecta una clave secreta.
5. `npm install` y `npm run dev` → http://localhost:5173. Inicia sesión con tu cuenta de la app; la
   primera vez escanea el QR con tu app de autenticación.

## Uso

- **Cola:** pendientes más antiguos primero, con filtro por modo (Liga/Libre) y reto. No aparecen
  tus propios intentos.
- **Revisión:** vídeo (enlace firmado de 10 min; la cola se renueva cada 8), qué cuenta, cómo debe
  grabarse, tiempo límite y duración. Puedes corregir el valor (en segundos para los tiempos): el
  panel te avisa y la corrección queda auditada.
- **Rechazo:** motivo predefinido o propio (3–300 caracteres). Lo ve el jugador.
- **Atajos:** `v` validar, `r` rechazar, `j`/`k` siguiente/anterior (no se aplican mientras escribes).
- **Historial:** tus decisiones (o todas, si eres `admin`).
- La sesión se cierra tras 15 min sin actividad (`VITE_IDLE_TIMEOUT_MINUTES`) y al cerrar la pestaña.

## Estructura

| Carpeta                | Papel                                                                                                          |
| ---------------------- | -------------------------------------------------------------------------------------------------------------- |
| `src/config/env.ts`    | Configuración pública validada (único sitio que lee `import.meta.env`).                                        |
| `src/auth/`            | Gateway de Supabase Auth (sesión en `sessionStorage`, PKCE, TOTP), estado de sesión, login, 2FA e inactividad. |
| `src/api/`             | Cliente `openapi-fetch` con timeout y token; `ApiProvider` cierra la sesión ante 401 o `staff_only`.           |
| `src/review/`          | Hooks de datos, cola, panel de revisión, historial, formato y validación del origen del vídeo.                 |
| `src/layout/Shell.tsx` | Marco: confirma el rol con `GET /admin/me` antes de mostrar nada.                                              |
| `src/theme/`           | Tokens (copia idéntica de los del móvil, lo comprueba un test) como variables CSS.                             |
| `security-headers.ts`  | CSP y cabeceras de seguridad; el build emite `dist/_headers`.                                                  |

## Comandos

```bash
npm run dev            # desarrollo (CSP laxa por el HMR)
npm run lint           # ESLint + Prettier
npm run typecheck
npm test               # Vitest + Testing Library
npm run build          # dist/ + _headers con la CSP de producción
npm run preview        # sirve dist/ con las cabeceras de producción
npm run check:secrets  # ningún secreto en el bundle
npm run api:types      # tras cambiar /admin/* en la API
```

## Despliegue (Fase 9, pendiente)

Cualquier hosting estático que respete `_headers` (Cloudflare Pages, Netlify) o que configure las
mismas cabeceras. Recuerda añadir el origen definitivo a `CORS_ORIGINS` de la API y construir con las
variables `VITE_*` de producción para que la CSP apunte a los orígenes reales.
