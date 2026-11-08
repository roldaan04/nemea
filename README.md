# NEMEA

> Hazlo. Mídelo. Supéralo.

App móvil de retos físicos y de habilidad con competición social: retos medibles, Liga semanal
(3 huecos), rankings mensuales, progresión y recompensas. **Pagar mejora la experiencia, nunca la
posición en el ranking.**

## Estructura

```
apps/
  mobile/        Expo SDK 58 + React Native + TypeScript strict + Expo Router
  api/           FastAPI + Python 3.12 + SQLAlchemy 2 + Alembic + PostgreSQL
infra/           docker-compose (PostgreSQL 17 local)
docs/
  producto.md · marca.md · roadmap.md · decisiones-pendientes.md
  adr/           decisiones de arquitectura
  brand/logos/   pack maestro de logos (SVG/PNG, iconos de app, splash)
  referencias/   moodboard de pantallas y vista general de logos
.claude/         instrucciones y skills para Claude Code (CLAUDE.md en la raíz)
.github/         CI (lint, typecheck y tests de móvil y API)
```

## Requisitos

- Node.js 24 LTS (`.nvmrc`) y npm
- Python 3.12 gestionado con [uv](https://docs.astral.sh/uv/)
- Docker Desktop
- App **Expo Go** en el móvil (último SDK) o un build de desarrollo con EAS

## Puesta en marcha

```bash
# 1. Base de datos
docker compose -f infra/docker-compose.yml up -d db

# 2. API
cd apps/api
cp .env.example .env
uv sync && uv run alembic upgrade head
uv run python -m app.scripts.seed_challenges             # catálogo de retos (idempotente)
uv run uvicorn app.main:create_app --factory --reload   # http://localhost:8000/docs

# 3. Móvil (otra terminal)
cd apps/mobile
npm install
npx expo start                                          # escanea el QR con Expo Go
```

Comandos de calidad y detalles: `CLAUDE.md`, `apps/api/README.md` y `apps/mobile/README.md`.

## Estado

Fases 0, 1 y 2 completas en código (fundaciones, identidad y perfil, catálogo). Las Fases 1 y 2
están pendientes de la prueba manual con Supabase real. Siguiente: Fase 3, Liga, participaciones
e intentos (`docs/roadmap.md`).

## Pendiente de tu lado

- Cerrar la viabilidad legal del nombre y el dominio antes de crear cuentas de tienda (el bundle id
  `com.tuadministrativo.nemea` es provisional).
- Prueba manual guiada con Supabase real: JWKS, email con SMTP propio y borrado de un usuario
  de prueba (`docs/roadmap.md`).
- Subir las fotos del catálogo al bucket público `challenge-media`.
