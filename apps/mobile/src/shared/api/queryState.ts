/**
 * `true` si una consulta falló y no tiene datos que mostrar.
 *
 * En TanStack Query v5, un refresco fallido marca `isError` aunque conserve los datos anteriores.
 * Las pantallas solo deben sustituirse por un error cuando no hay nada que enseñar; con datos,
 * se siguen mostrando (auditoría I4).
 */
export function failedWithoutData(query: { isError: boolean; data: unknown }): boolean {
  return query.isError && query.data === undefined;
}
