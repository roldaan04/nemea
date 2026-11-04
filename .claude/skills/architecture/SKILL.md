---
name: architecture
description: Technical architecture and directory conventions for the NEMEA monorepo (React Native Expo + FastAPI + PostgreSQL Supabase). Use for scaffolding, models, endpoints, migrations and infrastructure decisions.
---
# Arquitectura objetivo: simple y escalable

## Topología
App Expo (Android/iOS) → HTTPS REST FastAPI → PostgreSQL (Supabase). Supabase Auth emite tokens que la API valida (JWKS, issuer/audience, expiración y roles según configuración). Storage privado recibe vídeos con subida directa autorizada mediante URLs o tokens temporales emitidos por servidor. Admin web (posterior) consume la MISMA API.

## Árbol (crear solo lo que exija la fase)
```
apps/
  mobile/                # Expo + TypeScript + Expo Router
    app/                 # rutas
    src/features/        # auth, challenges, attempts, ranking, profile, wallet, social...
    src/shared/          # http, theme (tokens), components, brand, util
  api/                   # FastAPI + Python
    app/main.py
    app/core/            # settings, security, database
    app/modules/         # users, challenges, attempts, scoring, wallets, seasons, social...
    tests/               # incl. tests/rules/ para invariantes de nemea-producto
  admin/                 # futuro React + TypeScript
packages/                # SOLO si surge código TypeScript compartido real
infra/                   # docker-compose, scripts, deploy, config no sensible
docs/
.claude/skills/
```
No se comparten modelos Python como si fueran paquetes TS: OpenAPI → cliente TS tipado (p. ej. `openapi-typescript`), generado cuando haya endpoints estables.

## Prácticas
- Módulos por dominio y separación router → service → repository/model cuando el caso lo amerite; evitar abstracciones ceremoniales.
- SQLAlchemy 2 + Alembic como ÚNICA autoridad de migraciones. NO ejecutar migraciones históricas de Lovable ni de otros prototipos.
- DB constraints, foreign keys, unique indexes, transacciones, locking apropiado (`SELECT … FOR UPDATE` en saldos y huecos) e idempotency keys para gasto/concesión/validación.
- Ledger inmutable de monedas, diamantes, puntos y XP; saldos como proyecciones actualizadas en la misma transacción.
- Fechas UTC en BD; semana y temporada según zona horaria de negocio (pendiente de aprobar).
- El backend decide cupos, modo, número de intentos, puntuación y permisos. Mobile muestra estados, no impone seguridad.
- Healthcheck (`/health`), logging estructurado sin secretos, errores con formato consistente (`{code, message, details}`), configuración por entorno (pydantic-settings), tests con BD aislada.
- TanStack Query para estado remoto; Zustand solo estado local transversal; no duplicar caches de servidor.
- Autorización en la API y RLS defensiva en Supabase donde corresponda; credenciales de servicio solo en backend.
- Compras in-app: verificación de recibos en servidor (App Store Server API / Google Play Developer API o un proveedor tipo RevenueCat con webhook) → asiento en ledger. Nunca confiar en el cliente.

## Plan vídeo
Reservar intento en API → abrir cámara (expo-camera) → grabación local → solicitar autorización de subida → upload directo resumible si procede → confirmar en API verificando objeto/tamaño/tipo/duración → estado pendiente → validación admin → ranking. No mandar archivos grandes a través de FastAPI. Grabar solo desde cámara dificulta pero NO garantiza autenticidad. Definir retención y borrado de vídeos (RGPD).

## Herramientas
- Entorno local: API + PostgreSQL aislado con Docker Compose; Supabase remoto de dev solo cuando haga falta (Auth/Storage). `.env.example` sin secretos.
- Python: uv, pytest, Ruff (lint + format), Alembic.
- TS: TypeScript strict, ESLint, Prettier, Jest + React Native Testing Library para componentes y casos clave.
- CI (GitHub Actions) desde la Fase 0: lint + typecheck + tests de ambas apps.
- Builds móviles con EAS cuando toque probar en dispositivo.
- No desplegar arquitectura distribuida ni Redis/workers hasta necesidad acreditada (cierres de temporada: empezar con un endpoint/admin job o cron programado).
