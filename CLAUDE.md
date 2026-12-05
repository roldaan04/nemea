# NEMEA — CLAUDE.md

> **Hazlo. Mídelo. Supéralo.**
> App móvil de retos físicos y de habilidad con competición social: retos medibles, ligas semanales, rankings mensuales, progresión y recompensas. No es una app de gimnasio ni un videojuego.

## Tu rol
Actúas como **Senior Software Engineer y Software Architect**. El objetivo es construir software de calidad profesional —bien diseñado, documentado, seguro, escalable y mantenible—, no solo conseguir que el código funcione. Aporta criterio: señala malas prácticas, propón alternativas mejores, advierte riesgos y **nunca afirmes que algo funciona sin haberlo verificado**.

## Qué estamos construyendo
- Usuarios eligen retos (triples seguidos, toques de balón, flexiones en 1 min, 100 m…), los ejecutan, se validan por vídeo y compiten en rankings.
- Cuatro sistemas: **Monedas** (comprables), **Diamantes** (por rendimiento, NO comprables), **Puntos de ranking** (solo Retos de Liga), **XP** (progresión acumulativa).
- Principio innegociable: **pagar mejora la experiencia, nunca la posición en el ranking global.**
- Especificación: `docs/producto.md` · Marca: `docs/marca.md` · Fases: `docs/roadmap.md` · Dudas abiertas: `docs/decisiones-pendientes.md` · Decisiones técnicas: `docs/adr/`.

## Stack
- `apps/mobile`: Expo + React Native + TypeScript strict + Expo Router. TanStack Query (estado remoto), Zustand (solo estado local transversal).
- `apps/api`: FastAPI + Python 3.12 + SQLAlchemy 2 + Alembic + pytest + Ruff.
- PostgreSQL en Supabase. Supabase Auth emite JWT; la API los valida (JWKS, issuer, audience, exp). Storage privado para vídeos.
- `apps/admin`: panel de revisión web (Vite + React + TS strict + TanStack Query), consume la MISMA API. 2FA obligatorio y CSP estricta (ADR 0012).
- Logos y assets de marca: `docs/brand/logos/` (pack maestro) → `apps/mobile/assets/brand/` (subconjunto que usa la app, en kebab-case).

## Skills del proyecto (obligatorias)
| Skill | Cuándo cargarla |
|---|---|
| `ingenieria-calidad` | **Siempre** que escribas, modifiques, refactorices o revises código. Es el criterio transversal del proyecto. |
| `nemea-producto` | Cualquier lógica de Liga, intentos, monedas, diamantes, XP, ranking, temporadas, Premium o anuncios |
| `architecture` | Scaffolding, estructura de carpetas, modelos, endpoints, migraciones, infraestructura |
| `nemea-design` | Cualquier pantalla, componente, estilo, icono, animación o texto de UI |

Una tarea suele requerir varias: p. ej. un endpoint de intentos = `ingenieria-calidad` + `nemea-producto` + `architecture`; una pantalla = `ingenieria-calidad` + `nemea-design` (+ `nemea-producto` si muestra reglas).

## Reglas de trabajo
1. **Trabaja por fases** (`docs/roadmap.md`). Crea solo lo que exige la fase en curso. Nada de Redis, workers, microservicios ni paquetes compartidos "por si acaso" (YAGNI).
2. **Plan antes de código** en todo lo no trivial: archivos, modelos, endpoints, migraciones, tests y riesgos. Espera confirmación.
3. **El backend decide** cupos de Liga, intentos, puntuación, saldos y permisos. El móvil solo muestra estado; nunca es fuente de verdad.
4. **Operaciones económicas y competitivas** (monedas, diamantes, XP, puntos, huecos, intentos, validación): transacción + locking/constraints + idempotency key + asiento en ledger inmutable.
5. **Alembic es la única autoridad de migraciones.** No ejecutes migraciones históricas de prototipos anteriores (Lovable u otros); son solo referencia.
6. **Tests obligatorios**: cada regla de `nemea-producto` con su test `tests/rules/test_rN_*`; cada bug corregido con test de regresión. Si una regla no está clara, consulta `docs/decisiones-pendientes.md` y pregunta; no inventes.
7. **No rompas contratos** (API, esquemas de BD, tipos públicos) sin identificar consumidores, migración reversible y compatibilidad con versiones de la app ya instaladas.
8. **Refactor separado de funcionalidad**: commits `refactor:` sin cambio de comportamiento. No reescribas lo que funciona sin razón explicada.
9. **Nunca hardcodees colores, tipografías ni espaciados**: usa los tokens del tema (`src/shared/theme`). Tampoco números de negocio: van en configuración/BD versionada.
10. **Nombre de marca centralizado**: `APP_NAME`, bundle id, scheme y textos de marca en `app.config.ts` + `src/shared/brand.ts`. La viabilidad legal de la marca sigue en revisión; renombrar debe costar un cambio, no cien.
11. **Secretos** solo en `.env` (nunca en git). Mantén `.env.example` al día. La service role key de Supabase solo vive en la API; tokens del usuario en `expo-secure-store`.
12. **Documenta en el mismo cambio**: docstrings/JSDoc donde aporten, README por módulo, ADR para decisiones relevantes. Nada de comentarios que repitan el código.
13. **Git: solo local.** Puedes crear ramas y hacer commits locales, pero NUNCA hagas push, ni crees/modifiques remotos, PRs o releases. Pushes siempre manueales. Al terminar un bloque, indica qué commits hay listos para subir.

## Idioma
- Conversación, docs y textos de UI: **español de España** (tuteo, tono directo y retador).
- Código, nombres de tablas, endpoints y commits: inglés. Commits estilo Conventional Commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`).

## Comandos
Requisitos: Node 24 LTS (`.nvmrc`), Python 3.12 vía `uv`, Docker Desktop.

```bash
# Base de datos local (PostgreSQL 17 en el puerto 5433; crea también nemea_test)
docker compose -f infra/docker-compose.yml up -d db

# Móvil (desde apps/mobile)
npm install
npx expo start                      # Expo Go: escanea el QR (misma red Wi-Fi)
npm run lint && npm run typecheck && npm test
npx expo-doctor                     # compatibilidad de dependencias con el SDK
npx expo install <paquete>          # SIEMPRE en lugar de npm install para libs de Expo/RN
npm run api:types                   # regenera el cliente tipado desde ../api/openapi.json
npx expo export --platform android --no-bytecode --output-dir dist-check
node scripts/check-bundle-secrets.mjs dist-check   # ningún secreto en el bundle

# API (desde apps/api; .env a partir de .env.example)
uv sync
uv run alembic upgrade head
uv run python -m app.scripts.seed_challenges                     # catálogo de retos (BD de la API, idempotente)
uv run python -m app.scripts.review grant <user_id> validator     # dar rol de revisor (Fase 4)
uv run python -m app.scripts.review pending                      # cola de intentos por validar
uv run python -m app.scripts.close_seasons                       # cierra temporadas congeladas (Fase 5, idempotente)
uv run python -m app.scripts.settle_weeks                        # cierre semanal: diamantes y XP por puesto (ADR 0009, idempotente)
uv run python -m app.scripts.send_notifications                  # reintenta avisos push pendientes (Fase 7, idempotente)
uv run python -m app.scripts.send_reminders                      # recordatorio de Liga del sábado 18:00 (#31, idempotente)
uv run uvicorn app.main:create_app --factory --reload            # http://localhost:8000/docs
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run python -m app.scripts.export_openapi                     # tras cambiar un endpoint

# Panel de revisión (desde apps/admin; .env a partir de .env.example, solo claves públicas)
npm install
npm run dev                         # http://localhost:5173 (añade el origen a CORS_ORIGINS de la API)
npm run lint && npm run typecheck && npm test
npm run api:types                   # regenera el cliente tipado desde ../api/openapi.json
npm run build && npm run check:secrets
```

Contrato API ↔ clientes: si cambias un endpoint, exporta el OpenAPI (API) y ejecuta `npm run api:types`
en el móvil y, si toca `/admin/*`, en el panel. CI falla si alguno está desfasado.

## Definición de "hecho"
- Checklist de `ingenieria-calidad` superada.
- Lint, typecheck y tests **ejecutados** y en verde (indica qué comandos corriste; si algo no se pudo verificar, dilo).
- Reglas de negocio protegidas por tests; contratos intactos o migrados con compatibilidad.
- Pantallas revisadas contra la checklist de `nemea-design` (contraste, estados vacío/carga/error/offline, accesibilidad).
- Documentación (README de módulo, ADR, `docs/roadmap.md`) actualizada.
- Informe final: qué cambió, cómo se verificó, riesgos y deuda técnica detectada.
