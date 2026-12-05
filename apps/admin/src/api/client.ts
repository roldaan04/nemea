import createClient from 'openapi-fetch';

import type { paths } from './schema';

/**
 * Cliente tipado de la API (generado de `apps/api/openapi.json`, `npm run api:types`).
 * El token va solo en la cabecera `Authorization` (nunca en cookies ni en la URL), así que no hay
 * superficie de CSRF. Cada petición tiene un tiempo máximo.
 */
export type ApiClient = ReturnType<typeof createClient<paths>>;

export const API_TIMEOUT_MS = 15_000;

export class ApiError extends Error {
  override name = 'ApiError';
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

type ErrorBody = { code?: unknown; message?: unknown };

export function toApiError(status: number, body: unknown): ApiError {
  const { code, message } = (body ?? {}) as ErrorBody;
  return new ApiError(
    status,
    typeof code === 'string' ? code : 'unknown_error',
    typeof message === 'string' ? message : 'Algo ha fallado. Inténtalo de nuevo.',
  );
}

export const isApiError = (error: unknown, code?: string): error is ApiError =>
  error instanceof ApiError && (code === undefined || error.code === code);

export function createApiClient(
  baseUrl: string,
  accessToken: () => Promise<string | null>,
  timeoutMs = API_TIMEOUT_MS,
): ApiClient {
  const client = createClient<paths>({
    baseUrl,
    fetch: async (request: Request) => {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      try {
        return await globalThis.fetch(request, { signal: controller.signal });
      } catch {
        throw new ApiError(0, 'network_error', 'Sin conexión con la API. Revisa tu red.');
      } finally {
        clearTimeout(timer);
      }
    },
  });
  client.use({
    async onRequest({ request }) {
      const token = await accessToken();
      if (token) request.headers.set('Authorization', `Bearer ${token}`);
      return request;
    },
  });
  return client;
}

/** Desenvuelve la respuesta de openapi-fetch: datos o `ApiError`. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await call;
  if (error !== undefined || data === undefined) throw toApiError(response.status, error);
  return data;
}
