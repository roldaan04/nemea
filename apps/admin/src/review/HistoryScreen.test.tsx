import { screen } from '@testing-library/react';

import { mockFetch, renderWithProviders } from '@/test/fakes';

import { HistoryScreen } from './HistoryScreen';

describe('HistoryScreen', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('muestra validaciones, correcciones y rechazos', async () => {
    mockFetch({
      'GET /admin/reviews': {
        body: {
          items: [
            {
              attempt_id: 'a1',
              challenge_title: 'Toques de balón',
              username: 'jugadora',
              mode: 'league',
              metric_kind: 'count',
              unit_label: 'toques',
              declared_value: 120,
              validated_value: 118,
              validation_status: 'validated',
              rejection_reason: null,
              reviewed_at: '2026-12-05T10:00:00Z',
              reviewer_username: 'revisora',
            },
            {
              attempt_id: 'a2',
              challenge_title: 'Flexiones',
              username: 'otro',
              mode: 'free',
              metric_kind: 'count',
              unit_label: null,
              declared_value: 40,
              validated_value: null,
              validation_status: 'rejected',
              rejection_reason: 'El vídeo está cortado o editado.',
              reviewed_at: '2026-12-05T11:00:00Z',
              reviewer_username: null,
            },
          ],
        },
      },
    });
    renderWithProviders(<HistoryScreen />);
    expect(await screen.findByText(/corregido a 118/)).toBeInTheDocument();
    expect(screen.getByText(/Rechazado · El vídeo está cortado/)).toBeInTheDocument();
  });

  it('historial vacío', async () => {
    mockFetch({ 'GET /admin/reviews': { body: { items: [] } } });
    renderWithProviders(<HistoryScreen />);
    expect(await screen.findByText('Aún no hay decisiones registradas.')).toBeInTheDocument();
  });
});
