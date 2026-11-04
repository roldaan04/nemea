# NEMEA · Roadmap por fases

Marca `[x]` al completar. Cada fase termina con lint, typecheck y tests en verde y una demo funcionando.

## Fase 0 · Fundaciones
- [ ] Monorepo según skill `architecture` (`apps/mobile`, `apps/api`, `infra`, `docs`).
- [ ] `apps/mobile`: Expo + TS strict + Expo Router + ESLint/Prettier + Jest. Tema oscuro fijo.
- [ ] Copiar `tokens.ts` a `src/shared/theme/`, cargar Sora e Inter, `src/shared/brand.ts` (APP_NAME, slogan).
- [ ] Componentes base: Button, Chip, SegmentedTabs, Card, StatTile, EmptyState, Skeleton, Wordmark.
- [ ] Shell de navegación con las 5 tabs y pantallas placeholder con datos mock.
- [ ] `apps/api`: FastAPI + settings + `/health` + SQLAlchemy 2 + Alembic + pytest + Ruff.
- [ ] `infra/docker-compose.yml` con PostgreSQL local. `.env.example` de ambas apps.
- [ ] CI GitHub Actions (lint + typecheck + tests).

## Fase 1 · Identidad y perfil
- [ ] Supabase Auth en móvil (email; Apple/Google después). Validación JWT en API (JWKS).
- [ ] Tabla `profiles`, endpoint `GET/PATCH /me`. Onboarding (3 pasos) y splash con isotipo.

## Fase 2 · Catálogo
- [ ] Modelo `challenges` + seed (Triples seguidos, Dominio de balón, 100 metros, Dominadas, Precisión, Flexiones 1 min).
- [ ] `GET /challenges`, `GET /challenges/{id}`. Pantallas Retos (con filtros) y Detalle. Inicio con destacado y recomendados.

## Fase 3 · Liga, participaciones e intentos (sin vídeo)
- [ ] Semanas de Liga, 3 huecos, irreversibilidad, intentos fijos (tests R1–R9).
- [ ] ConfirmLeagueSheet, Inicio "Tus retos de Liga x/3", pantalla de Ejecución con registro manual del resultado (temporal).

## Fase 4 · Vídeo y validación
- [ ] Grabación con expo-camera, subida directa firmada a Storage privado, confirmación en API.
- [ ] Estados pending/validated/rejected. Validación admin mínima (endpoint protegido por rol + pantalla simple o script).

## Fase 5 · Puntuación, ranking y temporadas
- [ ] `score_for()` con tabla versionada e interpolación (tests de límites).
- [ ] Ranking mensual, histórico y de amigos. Cierre de temporada y XP de cierre.

## Fase 6 · Economía y progresión
- [ ] Ledger inmutable + saldos (monedas, bonus Liga, diamantes, XP) con idempotencia y locking.
- [ ] Bonificación semanal, coste de Libres, recompensas de diamantes con tope en Libres.
- [ ] Niveles, logros (como datos), récords personales, celebraciones.

## Fase 7 · Social y viralidad
- [ ] Amigos, invitaciones, grupos privados con ranking. Deep links (expo-linking + universal links).
- [ ] ShareCard (view-shot) + compartir. Notificaciones push competitivas (expo-notifications).

## Fase 8 · Monetización
- [ ] IAP de monedas y suscripción Premium con verificación en servidor.
- [ ] Anuncios entre intentos (Free) con consentimiento (UMP/ATT). Tienda de cosméticos. Tienda de diamantes "Próximamente".

## Fase 9 · Admin web y lanzamiento
- [ ] `apps/admin`: validación de vídeos, gestión de retos y temporadas, moderación.
- [ ] Privacidad/RGPD, términos, analítica, crash reporting, builds EAS y fichas de tienda.
