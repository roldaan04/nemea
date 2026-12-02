# Feature `league` · Liga semanal

**Responsabilidad:** UI de los huecos de Liga:

- `LeagueSection`: el bloque «Tus retos de Liga x/y», con el día de reinicio.
- `LeagueSlotCard`: un hueco, ocupado o libre. Un hueco ocupado abre su participación y uno libre
  lleva al catálogo.
- `types.ts`: `LeagueSlot`, `LeagueWeek` y `toLeagueWeek`, que convierte la respuesta de
  `GET /league/week` en los huecos que pinta la UI.

**Reglas:** R2 (3 huecos por semana, iguales para Free y Premium), R3 (el hueco se gasta al
confirmar y no se deshace) y R4 (semana de lunes a lunes en Madrid). Las aplica el backend: el
móvil pinta los huecos que recibe, nunca asume cuántos hay, y muestra el reinicio que calcula la
API.

**Datos:** Inicio los muestra desde la Fase 3 con `useLeagueWeek` (`features/participations`). La
confirmación Liga/Libre y los bloqueos explicados viven en `features/participations`.
