import { isApiError } from '@/shared/api/errors';

/** Mensaje para el usuario a partir de un error de la API (ya viene en español). */
export function errorMessage(error: unknown, fallback = 'Algo ha fallado. Inténtalo de nuevo.') {
  return isApiError(error) ? error.message : fallback;
}
