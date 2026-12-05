import { screen } from '@testing-library/react';

import { fakeGateway, mockFetch, renderWithProviders, staffMe } from '@/test/fakes';

import { AuthGate } from '@/auth/AuthGate';

import { Shell } from './Shell';

describe('Shell', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('muestra quién revisa y con qué rol', async () => {
    mockFetch({ 'GET /admin/me': { body: staffMe } });
    renderWithProviders(<Shell>dentro</Shell>);
    expect(await screen.findByText(/Rita Revisora · @revisora · Revisor/)).toBeInTheDocument();
    expect(screen.getByText('dentro')).toBeInTheDocument();
  });

  it('envía el token solo en la cabecera Authorization', async () => {
    const fetch = mockFetch({ 'GET /admin/me': { body: staffMe } });
    renderWithProviders(<Shell>dentro</Shell>);
    await screen.findByText('dentro');
    const request = fetch.mock.calls[0]?.[0] as Request;
    expect(request.headers.get('Authorization')).toBe('Bearer token-de-prueba');
    expect(request.url).not.toContain('token');
  });

  it('cierra la sesión si la cuenta no es del equipo', async () => {
    mockFetch({
      'GET /admin/me': { status: 403, body: { code: 'staff_only', message: 'Solo staff' } },
    });
    const gateway = fakeGateway('aal2');
    renderWithProviders(
      <AuthGate>
        <Shell>dentro</Shell>
      </AuthGate>,
      { gateway },
    );
    expect(
      await screen.findByText('Esta cuenta no tiene permiso de revisión.'),
    ).toBeInTheDocument();
    expect(gateway.signOutCalls).toBe(1);
    expect(screen.queryByText('dentro')).not.toBeInTheDocument();
  });

  it('cierra la sesión si el token ya no vale', async () => {
    mockFetch({ 'GET /admin/me': { status: 401, body: { code: 'invalid_token', message: 'x' } } });
    const gateway = fakeGateway('aal2');
    renderWithProviders(
      <AuthGate>
        <Shell>dentro</Shell>
      </AuthGate>,
      { gateway },
    );
    expect(await screen.findByText('Tu sesión ha caducado. Vuelve a entrar.')).toBeInTheDocument();
    expect(gateway.signOutCalls).toBe(1);
  });
});
