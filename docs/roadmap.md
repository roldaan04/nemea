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
- [x] Revisión del contenido del catálogo (#25) y definición de Precisión (#24): catálogo v2 aprobado el 2026-12-06 (`docs/catalogo-propuesta.md`). «Tiros libres seguidos» sustituye a Precisión.
- [ ] Subir `challenges/tiros-libres-seguidos.jpg` al bucket `challenge-media` y ejecutar `seed_challenges` en cada BD.
- [x] Auditoría independiente de las Fases 0–2 y correcciones (2026-11-08): lock por usuario en el
  borrado de cuenta, caché del JWKS ante caídas, cursor con rango validado, logs sin datos
  personales y con `user_id`, `/openapi.json` oculto en producción, pantallas que no se pierden
  ante un refresco fallido, timeout HTTP en el móvil, escáner de JWT en el bundle y tests
  pendientes. Lo aplazado está en decisiones-pendientes (#26–#30).

## Fase 3 · Liga, participaciones e intentos ✅ (2026-12-02)
- [x] Decisiones #1 (lunes 00:00 Madrid), #2 (hueco gastado al confirmar), #3 (mejor intento) y #10 (Libres sin límite, uno abierto por reto).
- [x] Semanas de Liga calculadas, 3 huecos, irreversibilidad, intentos fijos copiados del reto, idempotencia y orden de bloqueo único (tests R1–R7 y R9). ADR 0004.
- [x] Móvil: ConfirmParticipationSheet (con calentamiento y seguridad), Inicio «Tus retos de Liga x/3», «Mis retos», pantalla de participación y ejecución de intentos (completada con vídeo en la Fase 4).
- [x] Prueba manual con Supabase real de las Fases 1–3 superada (2026-12-02). Corregido: fotos que no cargaban en Inicio.
- [ ] R8 (anuncio entre intentos para Free): punto de enganche listo; llega en la Fase 8.

## Fase 4 · Vídeo y validación ✅ (2026-12-02)
- [x] Grabación con expo-camera (sin audio, una por intento), subida directa firmada al bucket privado `attempt-videos` y confirmación verificada en la API (existencia, tamaño, tipo). ADR 0005.
- [x] Estados pending/validated/rejected con decisión definitiva; revisión por personal (`staff_members`) vía `/admin/attempts` y `app.scripts.review`. R9 pasa a «mejor intento validado».
- [x] Borrado de cuenta también borra los vídeos del usuario en Storage.
- [ ] Crear el bucket privado `attempt-videos` (límite 50 MB, tipos mp4/mov) y conceder el primer revisor (manual).
- [ ] Prueba manual con Supabase real de la Fase 4 (grabar, subir, validar y rechazar).
- [ ] Decisiones provisionales por confirmar: #11, #12, #13 (ver ADR 0005 §6). #16 y #23 antes de abrir la Liga.

## Fase 5 · Puntuación, ranking y temporadas ✅ (2026-12-03)
- [x] Decisiones #1 (mes natural, día 1 de margen, congelada el día 2), #4 (mismo reto y semana, recálculo), #5 (empates comparten puntos), #6 (podio fijo y percentil) y #12. ADR 0006.
- [x] `score_for()` con tabla versionada `r21-v1` e interpolación (tests de límites R21); recálculo por grupo al validar, con libro inmutable (trigger) y proyección.
- [x] Ranking mensual e histórico (`/rankings/*`, `/seasons/current`), cierre de temporada idempotente (`app.scripts.close_seasons`). Tests R18–R21, concurrencia e inmutabilidad.
- [x] Móvil: pestaña Ranking (Mensual · Histórico · Amigos «llega pronto»), podio, fila propia fija, puntos de Liga en la participación.
- [x] Ranking de amigos: hecho en la Fase 7. (XP de cierre de temporada: hecho en la Fase 6.)
- [ ] Prueba manual con Supabase real de la Fase 5 (ver `docs/supabase/prueba-manual-fases-1-3.md`).
- [ ] Programar `close_seasons` (cron del despliegue, Fase 9).

## Fase 6 · Economía y progresión ✅ (2026-12-03)
- [x] Decisiones #7 (bonus de Liga reservado), #8 (diamantes de Libre por percentil, sin tope), #9 (XP y niveles) y #10 (récords en Liga y Libre), más monedas y logros. ADR 0007.
- [x] Libro único (monedas, bonus, diamantes, XP) con monederos proyectados, idempotencia y orden de actualización sin interbloqueos (migración 0008, rellena los monederos existentes).
- [x] Bienvenida y monedas semanales, bonus de Liga, coste de Libres, diamantes y XP por puesto ajustables hasta congelar, XP de fin de temporada.
- [x] Niveles, logros como datos, récords personales y celebraciones. Tests R10–R15 y R22–R25.
- [x] Móvil: monedero, nivel y saldos en Inicio, progresión en Perfil, coste en la confirmación, recompensas en la participación y celebraciones (háptica, «reducir movimiento»).
- [ ] Prueba manual con Supabase real de la Fase 6 (ver `docs/supabase/prueba-manual-fases-1-3.md` §6).

## Fase 7 · Social y viralidad ✅ (2026-12-03)
- [x] Amistad mutua con solicitud (por @usuario exacto o invitación personal), perfil competitivo de un amigo sin vídeos, quitar y bloquear. ADR 0008.
- [x] Grupos privados (3 por persona, 50 miembros, sin chat) con ranking mensual e histórico; entrar por enlace o código, expulsar, regenerar código, traspaso al salir. Tests R19 y R28, concurrencia.
- [x] Avisos con patrón outbox: feed en la app + push de Expo (solicitudes, «te han superado», récord batido). `app.scripts.send_notifications` reintenta.
- [x] Enlaces `nemea://` (invitación, grupo, reto) con código para escribir a mano; el enlace abierto sin sesión se abre al entrar.
- [x] Móvil: pestaña Amigos (Amigos · Grupos · Actividad, distintivo de no leídos), ranking de amigos, pantallas de grupo y perfil, pieza compartible de resultado (R29).
- [ ] Aplicar la migración 0009 en Supabase y prueba manual de la Fase 7 (ver `docs/supabase/prueba-manual-fases-1-3.md` §7).
- [ ] Push en dispositivo: build de desarrollo de EAS con `EAS_PROJECT_ID` y credenciales FCM/APNs.
- [ ] Enlaces universales (https) cuando haya dominio (#14). Preferencias de avisos y horas de silencio (#31).
- [ ] Programar `send_notifications` (cron del despliegue, Fase 9).

### Corrección de economía y social (2026-12-03, ADR 0009)
- [x] Economía v2: 450 monedas semanales al saldo (con recuperación); la Liga se paga de las monedas; sin bonus reservado.
- [x] Diamantes y XP por puesto al cerrar la semana (lunes + 24 h), con tope semanal en Libre; `app.scripts.settle_weeks` (migración 0010). Logros solo con XP.
- [x] Una sola celebración por subida de nivel, animada del nivel inicial al final con la XP ganada.
- [x] Perfil de quien te pide amistad (aceptar/rechazar desde él) e «Invitar amigos» a un grupo ya creado.
- [ ] Aplicar la migración 0010 en Supabase y prueba manual (§8 de `docs/supabase/prueba-manual-fases-1-3.md`).
- [ ] Programar `settle_weeks` y `close_seasons` (cron del despliegue, Fase 9). Sin cron no se pagan diamantes.
- [ ] Revisión legal de monedas comprables + diamantes canjeables (#18) antes de la Fase 8.
- [x] (2026-12-05) Salir de un intento antes de grabar no lo gasta; desde «Grabar» cuenta (migración 0011, `POST /attempts/{id}/recording`).
- [ ] Aplicar la migración 0011 en Supabase.

### Iconografía (2026-12-05, ADR 0010)
- [x] Phosphor en lugar de lucide: registro semántico, tres categorías (funcional, estado, recompensa), contenedores teñidos y componentes `AppIcon`, `StatBadge`, `LeagueBadge`, `RewardIcon`. Bundle JS de Android: −35 %.
- [x] Estructura preparada para assets de recompensa (`assets/rewards/`, `REWARD_ASSETS`).
- [ ] Revisión visual en dispositivo (Expo Go) y, cuando haya, dibujos propios de trofeos y medallas.

### Detalle del ranking y perfil de jugador (2026-12-05, ADR 0011)
- [x] `GET /rankings/challenges/{id}?week=`: ranking por reto y semana de Liga con la mejor marca validada y los puntos (mismo grupo que R21).
- [x] `GET /players/{id}` y `/players/by-username/{username}`: perfil de cualquier jugador con desglose de puntos del mes (suma = total, R18), puesto, récords y, solo para su círculo, lo que juega esta semana. `/friends/{id}` queda *deprecated*.
- [x] Ranking mensual con «Tu temporada» (distancia al de delante, huecos de Liga) y «Líderes de la semana» (`GET /rankings/challenges/leaders`).
- [x] Móvil: pestaña «Por reto», perfiles desde rankings y grupos, «Mis retos» con marca, puesto y puntos, y «Tus puntos del mes» en Perfil.
- [ ] Revisión en dispositivo (Expo Go).
- [ ] Revisión legal de marcas públicas con menores (#15) antes de publicar.

### Panel de revisión web (2026-12-05, ADR 0012, adelantado de la Fase 9)
- [x] API: 2FA obligatorio (`aal2`) en `/admin/*`, límites de peticiones, `no-store`, CORS estricto, auditoría inmutable (`admin_audit_log`, migración 0012), `GET /admin/me`, `GET /admin/reviews` y filtros en la cola (sin intentos propios).
- [x] `apps/admin` (Vite + React): login, alta y verificación del 2FA, cola con filtros, revisión con vídeo y criterios, corrección del valor, rechazo con motivos, historial y atajos de teclado. CSP estricta, sesión en `sessionStorage` y cierre por inactividad.
- [ ] Activar el MFA TOTP en Supabase, aplicar la migración 0012 y probar el panel con Supabase real (guiado).
- [ ] Desplegar el panel (Fase 9) en un host que sirva el `_headers` generado y con su origen en `CORS_ORIGINS`.
- [ ] Limitador de peticiones compartido (hoy en memoria, una sola instancia) antes de escalar la API.

### Guía, historial y preferencias de avisos (2026-12-05, ADR 0013)
- [x] `GET /rules` y guía «Cómo funciona» en Perfil, con enlaces desde la Liga y guía de primera vez en Inicio.
- [x] Historial de temporadas y racha de semanas de Liga en el perfil de jugador y en «Tu temporada».
- [x] Avisos de intento validado / no validado, recordatorio de Liga del sábado y logro desbloqueado.
- [x] Preferencias de push por categoría y horas de silencio (`/me/notification-preferences`, migración 0013) y pantalla «Avisos».
- [ ] Aplicar las migraciones 0012 y 0013 en Supabase.
- [ ] Programar en cron `send_reminders` (cada hora o el sábado a las 18:00) junto a `send_notifications`, `settle_weeks` y `close_seasons`.
- [ ] Revisión en dispositivo (Expo Go para la guía y «Avisos»; build de EAS para el push).

## Fase 8 · Monetización
- [ ] IAP de monedas y suscripción Premium con verificación en servidor (tras la revisión legal #18).
- [ ] Anuncios entre intentos (Free) con consentimiento (UMP/ATT). Tienda de cosméticos. Tienda de diamantes "Próximamente".

## Fase 9 · Admin web y lanzamiento
- [ ] `apps/admin`: gestión de retos y temporadas, moderación (la validación de vídeos ya está, ver arriba).
- [ ] Privacidad/RGPD, términos, analítica, crash reporting, builds EAS y fichas de tienda.
