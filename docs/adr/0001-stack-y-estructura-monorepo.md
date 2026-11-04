# ADR 0001 · Stack y estructura del monorepo

- **Estado:** aceptado
- **Fecha:** 2026-11-04
- **Fase:** 0 (fundaciones)

## Contexto

NEMEA es una app móvil (iOS/Android) de retos físicos con competición. Tiene reglas económicas y
competitivas que no se pueden romper: huecos de Liga, intentos, ledger y anti-pay-to-win. El
equipo es pequeño y el producto aún no está validado. Necesitamos una base que:

- permita iterar rápido en móvil sin mantener dos apps nativas;
- ponga todas las reglas de negocio en un backend tipado y testeable (el móvil nunca es fuente
  de verdad);
- garantice la integridad de los datos en la base de datos (transacciones, locking, constraints);
- no meta infraestructura distribuida antes de tiempo (YAGNI).

## Decisión

### Estructura

```
apps/mobile   Expo (React Native) + TypeScript strict + Expo Router
apps/api      FastAPI + Python 3.12 + SQLAlchemy 2 + Alembic
infra/        docker-compose (PostgreSQL local) y configuración no sensible
docs/         producto, marca, roadmap, decisiones pendientes, ADRs, pack de logos
.github/      CI
```

- **Monorepo sin workspaces de npm ni paquetes compartidos.** Solo hay una app JS. Los workspaces
  complican la resolución de dependencias de Metro/Expo sin aportar nada todavía. Se añadirán
  cuando exista `apps/admin` y haya código TS compartido real. Los tipos de la API llegarán a los
  clientes generando un cliente desde OpenAPI (`openapi-typescript`), no compartiendo modelos.

### Móvil

- **Expo SDK 58** (RN 0.88, React 19.3, TS 6.0) con **Expo Router** (`js-tabs`), plantilla
  `blank-typescript` (la `default` arrastra módulos que no usamos).
- **Node 24 LTS** (el SDK 58 exige ≥ 22.13).
- `tokens.ts` es la única fuente de estilos y está sincronizado con la skill `nemea-design`
  (un test lo comprueba). ESLint prohíbe colores hex fuera de los tokens y el nombre de marca fuera
  de `brand.ts`.
- `app.config.ts` lee `brand.ts` y `tokens.ts` mediante `tsx/cjs` (recomendación oficial de Expo).
- Organización `app/` (rutas) → `src/features/<dominio>` → `src/shared`. Dependencias en una sola
  dirección.
- Tests: Jest (`jest-expo`) + React Native Testing Library 14 (APIs asíncronas).
- **Diferido:** TanStack Query y Zustand (no hay estado remoto en la Fase 0), Reanimated (basta
  `Animated` hasta ProgressRing y celebraciones, Fase 3), NetInfo (estado offline, con datos reales).

### API

- **FastAPI** con factoría `create_app(settings)`: la configuración se lee al arrancar y los tests
  inyectan la suya.
- **SQLAlchemy 2 síncrono + psycopg 3** y endpoints `def`, que FastAPI ejecuta en un threadpool.
- **Alembic** como única autoridad de migraciones, en `migrations/` para no chocar con el paquete
  `alembic`. Convención de nombres de constraints para migraciones reversibles.
- Errores con contrato único `{code, message, details}` y `X-Request-ID` en todas las respuestas.
- Logging estructurado con **structlog**: JSON fuera de local, redacción de secretos y tracebacks
  sin variables locales.
- **Calidad:** Ruff (lint + format), **mypy strict** y pytest sobre **PostgreSQL real**: BD
  `*_test`, rollback por test y test de ida y vuelta de migraciones.

### Infraestructura

- PostgreSQL 17 local en Docker (misma versión mayor que Supabase), en el puerto 5433 del host.
- Supabase (Auth + Storage) remoto a partir de la Fase 1. La API valida los JWT (JWKS).
- CI en GitHub Actions: lint, typecheck y tests de ambas apps, más `expo-doctor` y migraciones
  desde cero.

## Alternativas consideradas

| Alternativa | Por qué no (ahora) |
|---|---|
| SQLAlchemy async (asyncpg / psycopg async) | Más complejidad: sesiones async, lazy-load prohibido, greenlets. Sin beneficio medido a esta escala. `FOR UPDATE` y transacciones son más simples en síncrono. Revisable si un perfil lo justifica. |
| SQLite en tests | No reproduce constraints, `FOR UPDATE` ni tipos de PostgreSQL, justo lo crítico en NEMEA. |
| npm workspaces / Turborepo | Sin código compartido aún. Riesgo de problemas de hoisting con Metro. |
| Supabase como backend (RLS + Edge Functions) | La lógica económica y competitiva necesita transacciones complejas, tests de reglas e idempotencia en un servicio tipado. RLS queda como defensa en profundidad. |
| Reanimated desde el día 1 | Dependencia nativa con plugin de Babel que aún no aporta nada. |
| pyright en lugar de mypy | Ambos valen. mypy tiene plugin oficial de pydantic. |

## Consecuencias

- **Positivas:** reglas de negocio centralizadas y testeadas contra PostgreSQL real, contratos
  claros, cambiar la marca cuesta un cambio, y CI desde el primer commit.
- **Negativas / riesgos:**
  - SDK de Expo con cadencia rápida: cada salto mayor exige migración. Expo Go solo soporta el
    último SDK.
  - Los endpoints síncronos consumen hilos del pool; vigilar con carga real.
  - Los tests que necesiten commits reales (concurrencia, Fase 3) requerirán una fixture propia
    que limpie tablas.
  - El icono y el splash propios no se ven en Expo Go: hace falta un build de preview (EAS).
