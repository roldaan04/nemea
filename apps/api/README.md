# NEMEA API

FastAPI + Python 3.12 + SQLAlchemy 2 (síncrono) + Alembic + PostgreSQL. Decisiones en
`docs/adr/0001-stack-y-estructura-monorepo.md`.

## Arranque local

```bash
docker compose -f infra/docker-compose.yml up -d db   # desde la raíz del repo
cd apps/api
cp .env.example .env                                   # una vez
uv sync
uv run alembic upgrade head
uv run python -m app.scripts.seed_challenges         # catálogo de retos (idempotente)
uv run uvicorn app.main:create_app --factory --reload  # http://localhost:8000/docs
```

El seed escribe en la BD de `DATABASE_URL` (el PostgreSQL de Docker en desarrollo), no en
Supabase. Las variables vacías del `.env` (`LOG_JSON=`) usan su valor por defecto.

## Calidad

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy          # strict
uv run pytest        # usa la BD nemea_test (se niega a usar una BD que no acabe en _test)
```

## Estructura

```
app/
  main.py              create_app(): factoría (settings, logging, middleware, routers)
  core/
    config.py          Settings (pydantic-settings); falla al arrancar nombrando la variable
    auth.py            Validación de JWT de Supabase (JWKS) + dependencia CurrentUser
    rate_limit.py      Límite de peticiones en memoria (instancia única, ver ADR 0002)
    supabase_admin.py  API de administración de Supabase Auth (borrado de usuario)
    supabase_storage.py Storage: subidas y descargas firmadas, metadatos y borrado de vídeos
    locks.py           cerrojo único por usuario (orden de bloqueo, ADR 0004)
    logging.py         structlog: JSON fuera de local, redacción de secretos, sin locals
    request_context.py X-Request-ID + log de acceso
    errors.py          AppError y handlers → {code, message, details}
    database.py        Base (naming convention), engine, sesión por petición
  modules/<dominio>/   router → service → models (ver app/modules/README.md)
    profiles/          identidad y perfil (ver su README)
    challenges/        catálogo de retos y su seed versionado (ver su README)
    participations/    Liga semanal, participaciones, intentos y vídeo (ver su README)
    review/            validación de intentos por vídeo y personal revisor (ver su README)
  scripts/export_openapi.py   genera openapi.json (contrato del cliente móvil)
  scripts/seed_challenges.py  sincroniza el catálogo de retos con la BD de la API
  scripts/review.py           revisión de intentos por terminal (grant, pending, validate, reject)
migrations/            Alembic (única autoridad de migraciones)
tests/                 pytest con PostgreSQL aislado; tests/rules/ para invariantes R1…R29
```

## Contrato de errores

Toda respuesta de error tiene la forma `{"code": str, "message": str, "details": obj | list | null}`
y lleva la cabecera `X-Request-ID` (también en los 500). Nunca incluye trazas ni SQL.

| Situación | HTTP | `code` |
|---|---|---|
| Error de dominio (`AppError`) | el suyo | el suyo (`league_slots_exhausted`…) |
| Validación de entrada | 422 | `validation_error` (sin eco de los valores) |
| Ruta inexistente | 404 | `not_found` |
| Sin token / token inválido / caducado | 401 | `invalid_token` / `token_expired` (+ `WWW-Authenticate`) |
| JWKS de Supabase inaccesible | 503 | `auth_unavailable` |
| Demasiadas peticiones | 429 | `rate_limited` (+ `Retry-After`) |
| BD no disponible (`/health/ready`) | 503 | `database_unavailable` |
| Error inesperado | 500 | `internal_error` |

## Endpoints (Fases 1–4)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health`, `/health/ready` | Liveness / readiness |
| GET | `/me` | Mi perfil (404 `profile_not_found` si no existe) |
| POST | `/me/profile` | Crear mi perfil tras verificar el email (idempotente) |
| PATCH | `/me` | Editar username, nombre visible y consentimiento comercial |
| DELETE | `/me` | Eliminar mi cuenta (perfil + usuario de Supabase Auth) |
| GET | `/usernames/{username}/availability` | Disponibilidad de username |
| GET | `/challenges` | Catálogo publicado (filtro `league_eligible`, cursor ligado al filtro) |
| GET | `/challenges/highlights` | Destacados y recomendados de Inicio |
| GET | `/challenges/{challenge_id}` | Ficha completa del reto (404 `challenge_not_found`) |
| GET | `/league/week` | Mis huecos de Liga de la semana (lunes 00:00 Madrid) y cuándo se reinician |
| GET | `/challenges/{challenge_id}/availability` | Qué puedo hacer con un reto (Liga/Libre, motivo) y mis participaciones abiertas |
| POST | `/participations` | Empezar un reto como Liga o Libre (`Idempotency-Key` obligatoria) |
| GET | `/participations`, `/participations/{id}` | Mis retos (solo los propios; cursor ligado al filtro `state`) |
| POST | `/participations/{id}/attempts` | Empezar el siguiente intento (`Idempotency-Key`, hora del servidor) |
| POST | `/attempts/{id}/video-upload` | URL firmada para subir el vídeo del intento al bucket privado |
| POST | `/attempts/{id}/result`, `/attempts/{id}/abandon` | Registrar el resultado con su vídeo (queda pendiente de validar) o abandonar |
| GET | `/admin/attempts` | Cola de intentos por validar (solo personal revisor) |
| POST | `/admin/attempts/{id}/validate`, `/admin/attempts/{id}/reject` | Validar (con valor corregido opcional) o rechazar con motivo |

Todos salvo `/health*` requieren `Authorization: Bearer <access token de Supabase Auth>`.

## Contrato OpenAPI

`openapi.json` está versionado y el móvil genera su cliente a partir de él. Si cambias un
endpoint: `uv run python -m app.scripts.export_openapi` (un test falla si está desfasado).

## Migraciones

```bash
uv run alembic revision --autogenerate -m "create profiles" --rev-id 0002
uv run alembic upgrade head
uv run alembic downgrade -1
```

Importa los modelos nuevos en `migrations/env.py` para que `--autogenerate` los detecte. Toda
migración debe ser reversible: `tests/test_database.py` hace `downgrade base` + `upgrade head`.
