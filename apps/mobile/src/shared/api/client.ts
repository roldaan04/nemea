import createClient from 'openapi-fetch';

import { requireEnv } from '@/shared/config/env';

import { networkError, toApiError } from './errors';
import type { paths } from './schema';

/**
 * Cliente HTTP tipado de la API, generado a partir de `apps/api/openapi.json`
 * (`npm run api:types`). Rutas, parámetros y respuestas se comprueban en compilación.
 *
 * `shared` no conoce Supabase: `features/auth` registra con `configureApiAuth` cómo obtener y
 * refrescar el token y qué hacer si la sesión ya no es válida.
 */
export type ApiClient = ReturnType<typeof createClient<paths>>;

export type ApiAuth = {
  getAccessToken: () => Promise<string | null>;
  /** Intenta renovar la sesión. Devuelve `true` si hay un token nuevo. */
  refreshSession: () => Promise<boolean>;
  /** La sesión no se pudo renovar: cerrar sesión localmente. */
  onSessionExpired: () => Promise<void>;
};

/**
 * Tiempo máximo de una petición a la API. Sin él, una red que no responde dejaba la app colgada
 * (por ejemplo, en el splash) hasta el timeout TCP del sistema (auditoría I4).
 */
export const API_TIMEOUT_MS = 15_000;

let auth: ApiAuth | null = null;
let client: ApiClient | null = null;

export function configureApiAuth(apiAuth: ApiAuth): void {
  auth = apiAuth;
}

/** `fetch` que aborta la petición si no responde en `timeoutMs` (se trata como fallo de red). */
function fetchWithTimeout(timeoutMs: number) {
  return async (request: Request): Promise<Response> => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      // `globalThis.fetch` en cada llamada: los tests lo sustituyen.
      return await globalThis.fetch(request, { signal: controller.signal });
    } finally {
      clearTimeout(timer);
    }
  };
}

export function createApiClient(
  baseUrl: string,
  { timeoutMs = API_TIMEOUT_MS }: { timeoutMs?: number } = {},
): ApiClient {
  const instance = createClient<paths>({ baseUrl, fetch: fetchWithTimeout(timeoutMs) });
  instance.use({
    async onRequest({ request }) {
      const token = await auth?.getAccessToken();
      if (token) request.headers.set('Authorization', `Bearer ${token}`);
      return request;
    },
  });
  return instance;
}

/** Cliente único de la app (perezoso: la configuración se valida antes de usarlo). */
export function api(): ApiClient {
  client ??= createApiClient(requireEnv().apiUrl);
  return client;
}

type FetchResult<T> = { data?: T; error?: unknown; response: Response };

async function send<T>(call: () => Promise<FetchResult<T>>): Promise<FetchResult<T>> {
  try {
    return await call();
  } catch {
    throw networkError();
  }
}

/**
 * Ejecuta una llamada y devuelve sus datos o lanza `ApiError`.
 *
 * Ante un 401 renueva la sesión y reintenta UNA vez; si vuelve a fallar, cierra sesión. `call`
 * es una función para poder repetir la petición con el token nuevo.
 */
export async function apiRequest<T>(call: () => Promise<FetchResult<T>>): Promise<T> {
  let result = await send(call);
  if (result.response.status === 401 && auth) {
    if (await auth.refreshSession()) {
      result = await send(call);
    }
    if (result.response.status === 401) {
      await auth.onSessionExpired();
    }
  }
  if (!result.response.ok) {
    throw toApiError(result.response.status, result.error);
  }
  return result.data as T;
}
