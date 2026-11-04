/** Espacio de no separación: evita que "1 %" o "2 intentos" se partan en dos líneas. */
export const NBSP = ' ';

/**
 * Formatea un entero con separador de miles en español de España ("1.240", "12.500").
 *
 * No usamos `Intl.NumberFormat('es-ES')` porque la norma CLDR para es-ES no agrupa números de
 * 4 cifras ("1240") y el diseño exige "1.240" en ranking, saldos y puntos.
 */
export function formatNumber(value: number): string {
  if (!Number.isFinite(value)) {
    throw new RangeError(`formatNumber espera un número finito, recibió ${value}`);
  }
  const sign = value < 0 ? '-' : '';
  const digits = Math.trunc(Math.abs(value)).toString();
  return sign + digits.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

/** Devuelve la forma singular o plural según `count` ("1 intento", "2 intentos"). */
export function pluralize(count: number, singular: string, plural: string): string {
  return `${formatNumber(count)}${NBSP}${count === 1 ? singular : plural}`;
}
