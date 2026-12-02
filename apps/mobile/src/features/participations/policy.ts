/**
 * Espejo de las cotas técnicas de la API (`apps/api/app/modules/participations/policy.py` y
 * `ATTEMPT_VIDEO_MAX_BYTES`), solo para avisar antes en la interfaz. La API decide siempre: si
 * difieren, manda su respuesta.
 */
export const MAX_COUNT_RESULT = 100_000;
export const MIN_TIME_RESULT_MS = 1;
export const MAX_TIME_RESULT_MS = 3_600_000;

/** Grabación: 10 minutos como mucho (el reto más largo) salvo que el reto tenga tiempo fijo. */
export const MAX_RECORDING_SECONDS = 600;
/** Margen sobre el tiempo fijo del reto para colocarse y empezar. */
export const RECORDING_MARGIN_SECONDS = 10;
/**
 * Por debajo del límite por archivo de Supabase (50 MB en el plan gratuito), con margen. A 720p y
 * ~600 kbit/s caben unos 10 minutos.
 */
export const MAX_RECORDING_BYTES = 48 * 1024 * 1024;
export const RECORDING_BITRATE = 600_000;

/** Duración máxima de la grabación para un reto (segundos). */
export function recordingLimitSeconds(timeLimitSeconds: number | null | undefined): number {
  if (!timeLimitSeconds) return MAX_RECORDING_SECONDS;
  return Math.min(timeLimitSeconds + RECORDING_MARGIN_SECONDS, MAX_RECORDING_SECONDS);
}

export type ParsedResult = { ok: true; value: number } | { ok: false; message: string };

/**
 * Resultado escrito por el usuario → valor de la API: repeticiones (entero) o milisegundos (desde
 * segundos con coma o punto decimal: «12,34»).
 */
export function parseResult(input: string, metricKind: string): ParsedResult {
  const text = input.trim().replace(',', '.');
  if (text === '') return { ok: false, message: 'Escribe tu resultado.' };
  if (metricKind === 'time') {
    if (!/^\d+(\.\d{1,3})?$/.test(text)) {
      return { ok: false, message: 'Escribe el tiempo en segundos, por ejemplo 12,34.' };
    }
    const ms = Math.round(Number(text) * 1000);
    if (ms < MIN_TIME_RESULT_MS || ms > MAX_TIME_RESULT_MS) {
      return { ok: false, message: 'El tiempo no es válido.' };
    }
    return { ok: true, value: ms };
  }
  if (!/^\d+$/.test(text)) return { ok: false, message: 'Escribe un número entero.' };
  const value = Number(text);
  if (value > MAX_COUNT_RESULT) return { ok: false, message: 'El resultado no es válido.' };
  return { ok: true, value };
}
