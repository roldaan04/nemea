# ADR 0013 · Guía de reglas, historial de temporadas y preferencias de avisos

- **Estado:** aceptado
- **Fecha:** 2026-12-05
- **Fase:** mejoras de producto sobre las Fases 5–7 (ADR 0006, 0008 y 0011)

## Contexto

Tres huecos detectados al revisar la app de punta a punta:

1. Las reglas (huecos de Liga, puntos, monedas, diamantes, XP) solo estaban en la documentación.
   El jugador no tenía dónde consultarlas y el móvil no debe copiar cifras de negocio.
2. El perfil de jugador mostraba el mes en curso, pero no las temporadas pasadas ni la constancia
   semana a semana.
3. Los avisos eran solo sociales y competitivos. Faltaban el resultado de la revisión, un
   recordatorio para no perder huecos de Liga y los logros. Tampoco había forma de silenciarlos
   (decisión #31, tomada el 2026-12-05).

## Decisión

### Reglas y guía
- `GET /rules` (con sesión, `Cache-Control: private, max-age=3600`) devuelve las cifras desde la
  configuración versionada: economía vigente, tabla de puntos R21, huecos por semana, días de
  margen de validación y paso de nivel. Sin cifras nuevas.
- El móvil pinta la guía «Cómo funciona» a partir de esa respuesta, nunca con constantes propias.
  Se abre desde Perfil, desde la confirmación de Liga (`/guide?section=league`) y como guía de
  primera vez en Inicio. Esta última se cierra para siempre con un indicador en SecureStore.

### Historial y racha
- `PlayerProfile` añade `season_history` (últimas 12 temporadas cerradas: puesto, puntos y
  participantes) y `streak` (`current_weeks`, `best_weeks`).
- La racha cuenta semanas de Liga consecutivas con alguna participación validada. Es la misma
  lógica que el logro «4 semanas seguidas», ahora en una sola función (`league_streak`). Sigue
  viva si su última semana es la actual o la anterior, porque la semana en curso aún no ha
  terminado.
- Los dos campos son aditivos: las apps instaladas los ignoran.

### Avisos y preferencias (#31)
- **Tipos nuevos:**
  - `attempt_validated`: incluye el puesto y los puntos actuales si es de Liga.
  - `attempt_rejected`: incluye el motivo.
  - `league_reminder`: el sábado desde las 18:00 en Madrid, solo a quien tiene huecos libres y
    algún dispositivo.
  - `achievement_unlocked`: `achievements.evaluate` ahora devuelve los logros recién
    desbloqueados. La revisión los avisa, así que economía no depende de notificaciones.
- **Categorías:** social, validaciones, recordatorios, ranking y logros. Silenciar una categoría
  solo quita el push (`push_status = skipped`); el feed recibe siempre todo.
- **Horas de silencio** (activables, por defecto activas): de 22:00 a 9:00 en Madrid. El push no
  se pierde: se aplaza con `ActivityEvent.push_after`, y la antigüedad máxima de 1 h se mide desde
  ese momento.
- **Idempotencia del recordatorio:** un índice único parcial
  (`user_id`, `payload->>'week'`) `WHERE kind = 'league_reminder'` garantiza un recordatorio por
  semana, aunque el script corra dos veces a la vez.
- **Datos:** la migración 0013 crea `notification_preferences` (una fila por usuario, con borrado
  en cascada) y añade `push_after` y el índice. Es reversible.
- **API:** `GET`/`PUT /me/notification-preferences` envían siempre el cuerpo completo; `PUT` es
  idempotente. No toca saldos ni puntos, y así consta en el test de R12.
- **Envío:** `app.scripts.send_reminders` crea los recordatorios y `send_notifications` los
  envía. No hacen falta workers.

## Alternativas descartadas
- **Reglas en el móvil:** duplicaban cifras y rompían la regla de configuración versionada.
- **Recordatorio programado con push local:** no conoce los huecos reales (los decide el backend)
  y no deja rastro en el feed.
- **Descartar el push en horas de silencio:** se perderían avisos útiles (por ejemplo, una
  validación a las 23:00). Aplazarlo cuesta una columna.
- **Zona horaria por usuario para el silencio:** hoy la app es solo para España. Se añadirá si se
  lanza fuera.

## Consecuencias
- **Compatibilidad:** las apps instaladas muestran los tipos nuevos con el icono genérico. Sus
  rutas (`/participations/{id}`, `/profile`, `/challenges?tab=league`) no estaban en su lista
  blanca, así que al pulsar no navegan. Es una degradación segura; la versión nueva ya las
  incluye.
- **Despliegue:** hay que aplicar la migración 0013 y programar `send_reminders` en cron.
- **Deuda:** el móvil repite el texto «de 22:00 a 9:00». Si cambia `policy.py`, hay que
  cambiarlo también, o exponerlo en `/rules`.
