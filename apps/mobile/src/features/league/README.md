# Feature `league` · Liga semanal

**Responsabilidad:** UI de los huecos de Liga. `LeagueSection` (bloque «Tus retos de Liga») y `LeagueSlotCard` (hueco ocupado
o libre), además del tipo `LeagueSlot`.

**Reglas:** R2 (3 huecos por semana, iguales para Free y Premium) y R3 (irreversible tras el primer
intento) se aplican en el backend (Fase 3). El móvil pinta los huecos que recibe y nunca asume
cuántos hay.

**Llega en la Fase 3:** `ConfirmLeagueSheet`, consumo de hueco y bloqueos explicados.

**Estado (Fase 2):** `LeagueSection` y `LeagueSlotCard` existen pero Inicio no los muestra: los
huecos no se inventan y llegarán de la API en la Fase 3 (decisiones-pendientes #27).
