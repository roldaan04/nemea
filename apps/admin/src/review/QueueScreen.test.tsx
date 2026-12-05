import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { mockFetch, pendingAttempt, renderWithProviders } from '@/test/fakes';

import { QueueScreen } from './QueueScreen';

const second = pendingAttempt({
  attempt_id: 'a2',
  challenge_id: 'c2',
  challenge_title: '100 m',
  username: 'velocista',
  metric_kind: 'time',
  unit_label: null,
  better: 'lower',
  declared_value: 11950,
});

function queueRoutes(items = [pendingAttempt(), second]) {
  const decisions: { path: string; body: unknown }[] = [];
  const record = (request: Request) => {
    void request
      .clone()
      .json()
      .then((body: unknown) => {
        decisions.push({ path: new URL(request.url).pathname, body });
      });
    return { body: { attempt_id: 'x' } };
  };
  const fetch = mockFetch({
    'GET /admin/attempts': { body: { items, total_pending: items.length } },
    'POST /admin/attempts/a1/validate': record,
    'POST /admin/attempts/a1/reject': record,
    'POST /admin/attempts/a2/validate': record,
  });
  return { fetch, decisions };
}

describe('QueueScreen', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('lista la cola y abre el primero', async () => {
    queueRoutes();
    renderWithProviders(<QueueScreen />);
    expect(await screen.findByText('2 pendientes')).toBeInTheDocument();
    const panel = screen.getByRole('region', { name: 'Intento de @jugadora' });
    expect(within(panel).getByText('Cada toque sin que el balón caiga.')).toBeInTheDocument();
    expect(panel.querySelector('video')).toHaveAttribute(
      'controlsList',
      'nodownload noremoteplayback',
    );
  });

  it('valida sin corrección y pasa al siguiente', async () => {
    const user = userEvent.setup();
    const { decisions } = queueRoutes();
    renderWithProviders(<QueueScreen />);
    await user.click(await screen.findByRole('button', { name: 'Validar (v)' }));
    await waitFor(() =>
      expect(decisions).toEqual([{ path: '/admin/attempts/a1/validate', body: {} }]),
    );
    expect(
      await screen.findByRole('region', { name: 'Intento de @velocista' }),
    ).toBeInTheDocument();
  });

  it('una corrección se avisa y se envía en la unidad de la API', async () => {
    const user = userEvent.setup();
    const { decisions } = queueRoutes([second]);
    renderWithProviders(<QueueScreen />);
    const input = await screen.findByLabelText(/Resultado validado/);
    await user.clear(input);
    await user.type(input, '12,10');
    expect(screen.getByText(/Vas a corregir el resultado/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Validar con corrección (v)' }));
    await waitFor(() =>
      expect(decisions).toEqual([{ path: '/admin/attempts/a2/validate', body: { value: 12100 } }]),
    );
  });

  it('rechaza con un motivo predefinido', async () => {
    const user = userEvent.setup();
    const { decisions } = queueRoutes();
    renderWithProviders(<QueueScreen />);
    await user.click(await screen.findByRole('button', { name: 'Rechazar (r)' }));
    const confirm = screen.getByRole('button', { name: 'Confirmar rechazo' });
    expect(confirm).toBeDisabled();
    await user.click(
      screen.getByRole('button', { name: 'La técnica no cumple las reglas del reto.' }),
    );
    await user.click(confirm);
    await waitFor(() =>
      expect(decisions).toEqual([
        {
          path: '/admin/attempts/a1/reject',
          body: { reason: 'La técnica no cumple las reglas del reto.' },
        },
      ]),
    );
  });

  it('no deja validar un vídeo de otro origen', async () => {
    queueRoutes([pendingAttempt({ video_url: 'https://evil.example.com/a.mp4' })]);
    renderWithProviders(<QueueScreen />);
    expect(await screen.findByText(/El vídeo no está disponible/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Validar (v)' })).toBeDisabled();
  });

  it('filtra por modo enviando el parámetro a la API', async () => {
    const user = userEvent.setup();
    const { fetch } = queueRoutes();
    renderWithProviders(<QueueScreen />);
    await screen.findByText('2 pendientes');
    await user.click(screen.getByRole('button', { name: 'Libre' }));
    await waitFor(() => {
      const urls = fetch.mock.calls.map(([request]) => (request as Request).url);
      expect(urls.some((url) => url.includes('mode=free'))).toBe(true);
    });
  });

  it('cola vacía', async () => {
    queueRoutes([]);
    renderWithProviders(<QueueScreen />);
    expect(await screen.findByText(/No hay intentos pendientes/)).toBeInTheDocument();
  });

  it('muestra el error de la API (p. ej. límite de decisiones)', async () => {
    const user = userEvent.setup();
    mockFetch({
      'GET /admin/attempts': { body: { items: [pendingAttempt()], total_pending: 1 } },
      'POST /admin/attempts/a1/validate': {
        status: 429,
        body: { code: 'rate_limited', message: 'Demasiadas peticiones. Espera un momento.' },
      },
    });
    renderWithProviders(<QueueScreen />);
    await user.click(await screen.findByRole('button', { name: 'Validar (v)' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Demasiadas peticiones');
  });
});
