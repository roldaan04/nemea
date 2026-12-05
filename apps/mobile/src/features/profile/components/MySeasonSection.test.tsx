import { render, screen, userEvent } from '@testing-library/react-native';

import { scoreItem } from '@/features/ranking/__fixtures__/scores';
import { usePlayerProfile } from '@/features/social/api';
import { playerProfile } from '@/features/social/__fixtures__/social';
import { toApiError } from '@/shared/api/errors';

import { MySeasonSection } from './MySeasonSection';

const mockRouter = { push: jest.fn(), navigate: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('@/features/social/api', () => ({ usePlayerProfile: jest.fn() }));

function given(overrides: Record<string, unknown>) {
  jest.mocked(usePlayerProfile).mockReturnValue({
    isPending: false,
    isError: false,
    data: undefined,
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

beforeEach(() => jest.clearAllMocks());

describe('MySeasonSection', () => {
  it('total, puesto y de dónde sale cada punto; se pide por tu usuario', async () => {
    const user = userEvent.setup();
    given({ data: playerProfile({ relationship: 'me', season_scores: [scoreItem()] }) });
    await render(<MySeasonSection username="javi" />);

    expect(usePlayerProfile).toHaveBeenCalledWith({ username: 'javi' });
    expect(screen.getByLabelText('110 puntos este mes')).toBeOnTheScreen();
    expect(screen.getByLabelText('Puesto 4 del mes')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: /^Sentadillas en 1 min/ }));
    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/challenges/[id]',
      params: { id: '10000000-0000-4000-8000-000000000001' },
    });
  });

  it('sin puntos este mes: lo explica y sin puesto', async () => {
    given({
      data: playerProfile({
        relationship: 'me',
        season_points: 0,
        season_rank: null,
        season_scores: [],
      }),
    });
    await render(<MySeasonSection username="javi" />);

    expect(screen.getByText(/Este mes aún no has puntuado/)).toBeOnTheScreen();
    expect(screen.queryByLabelText(/^Puesto/)).toBeNull();
  });

  it('«Ver mis retos» abre la pestaña «Mis retos» de Retos', async () => {
    const user = userEvent.setup();
    given({ data: playerProfile({ relationship: 'me' }) });
    await render(<MySeasonSection username="javi" />);

    await user.press(screen.getByRole('button', { name: 'Ver mis retos' }));
    expect(mockRouter.navigate).toHaveBeenCalledWith('/challenges?tab=mine');
  });

  it('error: mensaje y «Reintentar»', async () => {
    const user = userEvent.setup();
    const refetch = jest.fn();
    given({
      isError: true,
      refetch,
      error: toApiError(0, { code: 'network_error', message: 'x', details: null }),
    });
    await render(<MySeasonSection username="javi" />);

    expect(screen.getByText('No hemos podido cargar tus puntos.')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(refetch).toHaveBeenCalled();
  });

  it('carga: esqueleto anunciado', async () => {
    given({ isPending: true });
    await render(<MySeasonSection username="javi" />);

    expect(screen.getByLabelText('Cargando tus puntos')).toBeOnTheScreen();
  });
});
