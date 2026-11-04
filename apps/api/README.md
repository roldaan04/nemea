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
uv run uvicorn app.main:create_app --factory --reload  # http://localhost:8000/docs
```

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
    config.py          Settings (pydantic-settings) desde entorno / .env
    logging.py         structlog: JSON fuera de local, redacción de secretos, sin locals
    request_context.py X-Request-ID + log de acceso
    errors.py          AppError y handlers → {code, message, details}
    database.py        Base (naming convention), engine, sesión por petición
  modules/<dominio>/   router → service → models (ver app/modules/README.md)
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
| BD no disponible (`/health/ready`) | 503 | `database_unavailable` |
| Error inesperado | 500 | `internal_error` |

## Migraciones

```bash
uv run alembic revision --autogenerate -m "create profiles" --rev-id 0002
uv run alembic upgrade head
uv run alembic downgrade -1
```

Importa los modelos nuevos en `migrations/env.py` para que `--autogenerate` los detecte. Toda
migración debe ser reversible: `tests/test_database.py` hace `downgrade base` + `upgrade head`.
