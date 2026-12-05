import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import type { ReactNode } from 'react';
import { MemoryRouter } from 'react-router';

import { ApiProvider } from '@/api/ApiProvider';
import { AuthProvider } from '@/auth/AuthProvider';
import type { Assurance, AuthGateway } from '@/auth/gateway';
import { AuthError } from '@/auth/gateway';

export const API_URL = 'http://localhost:8000';

/** Gateway de auth en memoria: contraseña `secreta`, código TOTP `123456`. */
export function fakeGateway(initial: Assurance = 'none', mfa: 'enroll' | 'verify' = 'verify') {
  let state: Assurance = initial;
  const listeners = new Set<() => void>();
  const gateway: AuthGateway & { signOutCalls: number } = {
    signOutCalls: 0,
    async signIn(_email, password) {
      if (password !== 'secreta') throw new AuthError('Email o contraseña incorrectos.');
      state = mfa === 'enroll' ? 'aal1-enroll' : 'aal1-verify';
    },
    async signOut() {
      gateway.signOutCalls += 1;
      state = 'none';
    },
    async accessToken() {
      return state === 'none' ? null : 'token-de-prueba';
    },
    async assurance() {
      return state;
    },
    async enrollTotp() {
      return { factorId: 'f1', qrCode: 'data:image/svg+xml;base64,PHN2Zy8+', secret: 'ABC123' };
    },
    async verifyTotp(code) {
      if (code !== '123456') throw new AuthError('Código incorrecto o caducado.');
      state = 'aal2';
    },
    onChange(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
  return gateway;
}

type Route = { status?: number; body: unknown };
export type FetchRoutes = Record<string, Route | ((request: Request) => Route)>;

/** Sustituye `fetch`: la clave es `MÉTODO /ruta` (sin query). Devuelve el mock para inspeccionarlo. */
export function mockFetch(routes: FetchRoutes) {
  const mock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const request = input instanceof Request ? input : new Request(input, init);
    const { pathname } = new URL(request.url);
    const handler = routes[`${request.method} ${pathname}`];
    if (!handler) return new Response(JSON.stringify({ code: 'not_found' }), { status: 404 });
    const { status = 200, body } = typeof handler === 'function' ? handler(request) : handler;
    return new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    });
  });
  vi.stubGlobal('fetch', mock);
  return mock;
}

export function renderWithProviders(
  ui: ReactNode,
  { gateway = fakeGateway('aal2'), route = '/' }: { gateway?: AuthGateway; route?: string } = {},
) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider
        gateway={gateway}
        idleTimeoutMs={60_000}
        onSignedOut={() => queryClient.clear()}
      >
        <ApiProvider baseUrl={API_URL}>
          <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
        </ApiProvider>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

export const staffMe = {
  user_id: '00000000-0000-0000-0000-000000000001',
  username: 'revisora',
  display_name: 'Rita Revisora',
  role: 'validator',
};

export function pendingAttempt(overrides: Record<string, unknown> = {}) {
  return {
    attempt_id: 'a1',
    participation_id: 'p1',
    challenge_id: 'c1',
    challenge_title: 'Toques de balón',
    username: 'jugadora',
    mode: 'league',
    number: 1,
    declared_value: 120,
    metric_kind: 'count',
    unit_label: 'toques',
    better: 'higher',
    time_limit_seconds: 60,
    scoring: 'Cada toque sin que el balón caiga.',
    validation: 'Plano fijo, cuerpo entero.',
    submitted_at: '2026-12-05T10:00:00Z',
    video_duration_ms: 58_000,
    video_url: 'https://example.supabase.co/storage/v1/object/sign/videos/a1.mp4?token=x',
    ...overrides,
  };
}
