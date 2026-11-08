const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** `true` si el texto tiene forma de UUID (los ids de la API). Útil para parámetros de ruta. */
export function isUuid(value: unknown): value is string {
  return typeof value === 'string' && UUID.test(value);
}
