/** Día y mes en español («5 de diciembre») para un instante ISO 8601. */
export function formatDayMonth(isoDate: string): string {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) {
    throw new RangeError(`formatDayMonth espera una fecha ISO válida, recibió "${isoDate}"`);
  }
  return new Intl.DateTimeFormat('es-ES', { day: 'numeric', month: 'long' }).format(date);
}

/**
 * Nombre del día de la semana en español ("lunes") para un instante ISO 8601.
 *
 * TODO(decision-pendiente #1): usa la zona horaria del dispositivo. Cuando se apruebe la zona de
 * negocio, el backend enviará también la etiqueta o la zona para que todos vean el mismo día.
 */
export function formatWeekday(isoDate: string, timeZone?: string): string {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) {
    throw new RangeError(`formatWeekday espera una fecha ISO válida, recibió "${isoDate}"`);
  }
  return new Intl.DateTimeFormat('es-ES', { weekday: 'long', timeZone }).format(date);
}

const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;
const RELATIVE_DAYS = 7;

/** Tiempo transcurrido corto para feeds: «ahora», «hace 5 min», «hace 3 h», «hace 2 días» o fecha. */
export function formatTimeAgo(isoDate: string, now: Date): string {
  const elapsed = now.getTime() - new Date(isoDate).getTime();
  if (Number.isNaN(elapsed)) {
    throw new RangeError(`formatTimeAgo espera una fecha ISO válida, recibió "${isoDate}"`);
  }
  if (elapsed < MINUTE_MS) return 'ahora';
  if (elapsed < HOUR_MS) return `hace ${Math.floor(elapsed / MINUTE_MS)} min`;
  if (elapsed < DAY_MS) return `hace ${Math.floor(elapsed / HOUR_MS)} h`;
  const days = Math.floor(elapsed / DAY_MS);
  if (days < RELATIVE_DAYS) return days === 1 ? 'hace 1 día' : `hace ${days} días`;
  return formatDayMonth(isoDate);
}
