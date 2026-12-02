# NEMEA · Roadmap por fases

Marca `[x]` al completar. Cada fase termina con lint, typecheck y tests en verde y una demo funcionando.

## Fase 0 · Fundaciones ✅ (2026-11-04)
- [x] Monorepo según skill `architecture` (`apps/mobile`, `apps/api`, `infra`, `docs`). ADR 0001.
- [x] `apps/mobile`: Expo SDK 58 + TS strict + Expo Router + ESLint/Prettier + Jest/RNTL. Tema oscuro fijo.
- [x] `tokens.ts` en `src/shared/theme/` (sincronizado con la skill), Sora e Inter con splash, `src/shared/brand.ts` + `app.config.ts`.
- [x] Iconos de app (iOS, adaptive Android) y splash nativo (isotipo) desde `docs/brand/logos/`.
- [x] Componentes base: Button, Chip, SegmentedTabs, Card, StatTile, EmptyState, ErrorState, Skeleton, Wordmark, TabBar (+ AppText, Avatar, Photo, Screen, SectionHeader).
- [x] Shell de navegación con las 5 tabs; Inicio maquetada con datos mock; resto con EmptyState.
- [x] `apps/api`: FastAPI + settings + `/health` + `/health/ready` + errores `{code, message, details}` + logging estructurado + SQLAlchemy 2 + Alembic + pytest + Ruff + mypy.
- [x] `infra/docker-compose.yml` con PostgreSQL 17 local. `.env.example` de ambas apps.
- [x] CI GitHub Actions (lint + typecheck + tests de móvil y API). El job de la API no llegó a ejecutarse hasta el 2026-12-02: pedía `astral-sh/setup-uv@v10`, que no existe (corregido a `@v7`). *Confirmar en verde tras el push.*

## Fase 1 · Identidad y perfil · completa en código (2026-11-05), pendiente de prueba manual con Supabase real
- [x] Supabase Auth en móvil (email con código de 6 dígitos; Apple/Google después). Validación JWT en API por JWKS (ES256/RS256, iss, aud, exp). ADR 0002.
- [x] Tabla `profiles` (+ lápida `account_deletions`), `GET/PATCH/DELETE /me`, `POST /me/profile` idempotente y disponibilidad de username. Edad mínima 14 y consentimientos RGPD validados en la API.
- [x] Sesión en expo-secure-store, rutas protegidas, cliente HTTP tipado desde el OpenAPI y TanStack Query.
- [x] Onboarding (3 pasos), splash animado, registro, verificación, login, recuperación, crear/editar perfil, cerrar sesión y eliminar cuenta. Estados de carga, error y offline.
- [x] Seguridad: rate limiting básico, sin datos personales en logs, mensajes que no revelan si un email existe y escaneo de secretos del bundle en CI.
- [ ] Prueba manual guiada con Supabase real (JWKS, flujo de email con SMTP propio, borrado de un usuario de prueba).

## Fase 2 · Catálogo · completa en código (2026-11-05), pendiente de prueba manual con Supabase real
- [x] Modelo `challenges` (borradores incompletos, publicados completos con seguridad y calentamiento) y seed versionado por slug (Triples seguidos, Dominio de balón, 100 metros, Dominadas, Flexiones 1 min; Precisión en borrador). ADR 0003.
- [x] `GET /challenges` (filtro `league_eligible`, cursor ligado al filtro), `GET /challenges/highlights` y `GET /challenges/{id}`. Test de R6.
- [x] Móvil: tipos generados, `useInfiniteQuery`, catálogo con pestañas Todos / Liga / Libres / Mis retos, detalle (Descripción · Técnica, CTA desactivado hasta la Fase 3) e Inicio con destacados y recomendados reales.
- [x] Fotos con licencia de Pexels en `docs/brand/fotos/` (fuera del bundle).
- [ ] Subir las fotos al bucket público `challenge-media` (manual, panel de Supabase).
- [ ] Revisión del contenido del catálogo (decisiones-pendientes #25) y definición de Precisión (#24).
- [x] Auditoría independiente de las Fases 0–2 y correcciones (2026-11-08): lock por usuario en el
  borrado de cuenta, caché del JWKS ante caídas, cursor con rango validado, logs sin datos
  personales y con `user_id`, `/openapi.json` oculto en producción, pantallas que no se pierden
  ante un refresco fallido, timeout HTTP en el móvil, escáner de JWT en el bundle y tests
  pendientes. Lo aplazado está en decisiones-pendientes (#26–#30).

## Fase 3 · Liga, participaciones e intentos (sin vídeo)

**Antes de empezar (preparado el 2026-12-02):**
- Decisiones de producto que la bloquean (decisiones-pendientes):
  - #1: zona horaria y corte semanal (R4).
  - #2: ¿se libera un hueco marcado sin intentos? (R3).
  - #3: mejor intento o último (R9).
  - #10: ¿Libres repetibles sin límite? (R5).
- Se puede aplazar a la Fase 6 (economía): #7, el coste de Liga y la bonificación. La Fase 3 no
  cobra monedas.
- Los anuncios entre intentos (R8) llegan en la Fase 8. La Fase 3 deja el punto de enganche,
  sin anuncio.
- Compromisos ya decididos que se implementan aquí (ADR 0003 §7):
  - la participación copia los parámetros competitivos del reto;
  - el seed del catálogo se niega a cambiarlos en retos con participaciones.
- Recomendado antes de abrir la Liga, pero no bloquea el desarrollo: la prueba manual con Supabase
  real (Fases 1–2) y el aviso de salud de los Términos (#23).
- La base está verificada: auditoría de las Fases 0–2 corregida y CI de la API reparado
  (`setup-uv@v7`), con el job reproducido en Linux en verde.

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
