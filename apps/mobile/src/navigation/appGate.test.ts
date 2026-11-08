import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import { createElement, type ReactNode } from 'react';

import { useSessionStore } from '@/features/auth/sessionStore';
import type { Me } from '@/features/profile/api';
import { apiRequest } from '@/shared/api/client';
import { ApiError } from '@/shared/api/errors';

import { resolveGate, useAppGate, type GateInput } from './appGate';

// Sin red: la petición a /me la resuelve cada test.
jest.mock('@/shared/api/client', () => ({
  ...jest.requireActual('@/shared/api/client'),
  apiRequest: jest.fn(),
}));

const notFound = new ApiError(404, { code: 'profile_not_found', message: 'x' });
const offline = new ApiError(0, { code: 'network_error', message: 'x' });
const rateLimited = new ApiError(429, { code: 'rate_limited', message: 'x' });

const base: GateInput = {
  authStatus: 'signedIn',
  recovering: false,
  meStatus: 'success',
  meError: null,
  hasProfile: true,
};

describe('resolveGate', () => {
  it.each<[string, Partial<GateInput>, ReturnType<typeof resolveGate>]>([
    ['restaurando la sesión', { authStatus: 'loading' }, 'loading'],
    ['sin sesión', { authStatus: 'signedOut' }, 'signedOut'],
    ['recuperando contraseña con sesión temporal', { recovering: true }, 'signedOut'],
    ['comprobando el perfil', { meStatus: 'pending' }, 'loading'],
    [
      'sin perfil todavía',
      { meStatus: 'error', meError: notFound, hasProfile: false },
      'needsProfile',
    ],
    [
      'error al cargar el perfil',
      { meStatus: 'error', meError: offline, hasProfile: false },
      'error',
    ],
    ['refresco fallido con perfil', { meStatus: 'error', meError: offline }, 'ready'],
    [
      'perfil borrado en otro dispositivo',
      { meStatus: 'error', meError: notFound },
      'needsProfile',
    ],
    ['con perfil', {}, 'ready'],
  ])('%s', (_case, overrides, expected) => {
    expect(resolveGate({ ...base, ...overrides })).toBe(expected);
  });
});

describe('useAppGate', () => {
  const fetchMeMock = jest.mocked(apiRequest);

  function renderGate() {
    // gcTime infinito: sin temporizadores de recolección que sobrevivan al test.
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false, gcTime: Infinity } },
    });
    const wrapper = ({ children }: { children: ReactNode }) =>
      createElement(QueryClientProvider, { client: queryClient }, children);
    return renderHook(() => useAppGate(), { wrapper });
  }

  beforeEach(() => {
    fetchMeMock.mockReset();
    useSessionStore.setState({ status: 'signedIn', recovering: false });
  });

  it('sin sesión no pide el perfil', async () => {
    useSessionStore.setState({ status: 'signedOut' });

    const { result } = await renderGate();

    expect(result.current.gate).toBe('signedOut');
    expect(fetchMeMock).not.toHaveBeenCalled();
  });

  it('con perfil cargado pasa a ready', async () => {
    fetchMeMock.mockResolvedValue({ username: 'ana' } as Me);

    const { result } = await renderGate();

    await waitFor(() => expect(result.current.gate).toBe('ready'));
  });

  it('sin perfil todavía lleva a crearlo', async () => {
    fetchMeMock.mockRejectedValue(notFound);

    const { result } = await renderGate();

    await waitFor(() => expect(result.current.gate).toBe('needsProfile'));
  });

  it('si la primera carga falla, muestra el error', async () => {
    fetchMeMock.mockRejectedValue(rateLimited);

    const { result } = await renderGate();

    await waitFor(() => expect(result.current.gate).toBe('error'));
  });

  it('un refresco fallido con el perfil ya cargado no saca al usuario de la app', async () => {
    // Regresión (auditoría I4): TanStack marca `status: error` aunque conserve los datos.
    fetchMeMock.mockResolvedValueOnce({ username: 'ana' } as Me).mockRejectedValue(rateLimited);
    const { result } = await renderGate();
    await waitFor(() => expect(result.current.gate).toBe('ready'));

    await act(async () => result.current.retry());

    await waitFor(() => expect(fetchMeMock).toHaveBeenCalledTimes(2));
    expect(result.current.gate).toBe('ready');
  });
});
