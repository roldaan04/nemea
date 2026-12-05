/**
 * Formato de resultados y fechas del panel (mismas reglas que el móvil:
 * `apps/mobile/src/features/participations/format.ts`).
 */
const NBSP = ' ';
const numberFormat = new Intl.NumberFormat('es-ES');

export function formatResult(value: number, metricKind: string, unitLabel: string | null): string {
  if (metricKind === 'time') return `${(value / 1000).toFixed(2).replace('.', ',')}${NBSP}s`;
  const amount = numberFormat.format(value);
  return metricKind === 'count' && unitLabel ? `${amount}${NBSP}${unitLabel}` : amount;
}

export function formatDuration(ms: number | null): string {
  if (ms === null) return '—';
  const seconds = Math.round(ms / 1000);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

const dateFormat = new Intl.DateTimeFormat('es-ES', {
  dateStyle: 'short',
  timeStyle: 'short',
  timeZone: 'Europe/Madrid',
});

export const formatDateTime = (iso: string): string => dateFormat.format(new Date(iso));

export const modeLabel = (mode: string): string => (mode === 'league' ? 'Liga' : 'Libre');

/**
 * El valor que escribe el revisor está en la unidad que ve: segundos para los retos de tiempo
 * (la API guarda milisegundos). Devuelve null si no es un número válido.
 */
export function parseReviewValue(input: string, metricKind: string): number | null {
  const normalized = input.trim().replace(',', '.');
  if (!/^\d+(\.\d+)?$/.test(normalized)) return null;
  const value = Number(normalized);
  if (metricKind === 'time') return Math.round(value * 1000);
  return Number.isInteger(value) ? value : null;
}

export function reviewInputValue(value: number, metricKind: string): string {
  return metricKind === 'time' ? (value / 1000).toFixed(2).replace('.', ',') : String(value);
}
