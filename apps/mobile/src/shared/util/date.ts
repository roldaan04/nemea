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
