import { createContext, useContext, useMemo, type ReactNode } from 'react';

import { useAuth } from '@/auth/AuthProvider';

import { createApiClient, type ApiClient } from './client';

const ApiContext = createContext<ApiClient | null>(null);

/**
 * Cliente de la API con la sesión actual. Reacciona en un único sitio a los rechazos de acceso:
 * - 401: token caducado o revocado → se cierra la sesión.
 * - 403 `staff_only`: la cuenta ya no tiene rol de revisor → se cierra la sesión.
 * - 403 `mfa_required`: la sesión perdió el segundo factor → se vuelve a pedir.
 */
export function ApiProvider({ baseUrl, children }: { baseUrl: string; children: ReactNode }) {
  const { gateway, signOut, refresh } = useAuth();
  const client = useMemo(() => {
    const api = createApiClient(baseUrl, () => gateway.accessToken());
    api.use({
      async onResponse({ response }) {
        if (response.status === 401) {
          void signOut('expired');
        } else if (response.status === 403) {
          const body: unknown = await response
            .clone()
            .json()
            .catch(() => null);
          const code = (body as { code?: unknown } | null)?.code;
          if (code === 'staff_only') void signOut('no_access');
          if (code === 'mfa_required') void refresh();
        }
        return response;
      },
    });
    return api;
  }, [baseUrl, gateway, signOut, refresh]);
  return <ApiContext.Provider value={client}>{children}</ApiContext.Provider>;
}

export function useApi(): ApiClient {
  const client = useContext(ApiContext);
  if (!client) throw new Error('useApi fuera de ApiProvider');
  return client;
}
