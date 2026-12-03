import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { attempt, participation, participationInProgress } from '../__fixtures__/participations';
import { useParticipation } from '../api';
import { ParticipationScreen } from './ParticipationScreen';

const VALID_ID = '20000000-0000-4000-8000-000000000001';
const mockParams = { id: VALID_ID };
const mockRouter = {
  back: jest.fn(),
  replace: jest.fn(),
  push: jest.fn(),
  canGoBack: jest.fn(() => true),
};
const mockStart = { mutate: jest.fn(), isPending: false, isError: false, error: null };
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => mockParams,
}));
jest.mock('../api', () => ({
  useParticipation: jest.fn(),
  useStartAttempt: () => mockStart,
}));
const mockMe = { data: { username: 'javi', display_name: 'Javi' } as unknown };
jest.mock('@/features/profile/api', () => ({ useMe: () => mockMe }));
jest.mock('@/features/share/ShareResultSheet', () => {
  const { Text } = jest.requireActual<typeof import('react-native')>('react-native');
  return {
    ShareResultSheet: ({ result }: { result: { result: string; challengeTitle: string } }) => (
      <Text testID="share-sheet">{`${result.challengeTitle}: ${result.result}`}</Text>
    ),
  };
});

function given(overrides: Record<string, unknown>) {
  jest.mocked(useParticipation).mockReturnValue({
    isPending: false,
    isError: false,
    data: undefined,
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

beforeEach(() => {
  jest.clearAllMocks();
  mockParams.id = VALID_ID;
  mockMe.data = { username: 'javi', display_name: 'Javi' };
});

describe('ParticipationScreen', () => {
  it('carga', async () => {
    given({ isPending: true });

    await render(<ParticipationScreen />);

    expect(screen.getByLabelText('Cargando tu reto')).toBeOnTheScreen();
  });

  it('una participación ajena o inexistente se muestra como no encontrada', async () => {
    given({
      isError: true,
      error: toApiError(404, { code: 'participation_not_found', message: 'x', details: null }),
    });

    await render(<ParticipationScreen />);

    expect(
      screen.getByRole('header', { name: 'No encontramos esta participación' }),
    ).toBeOnTheScreen();
  });

  it('un id mal formado no llama a la API', async () => {
    mockParams.id = 'no-es-uuid';
    given({});

    await render(<ParticipationScreen />);

    expect(jest.mocked(useParticipation)).toHaveBeenCalledWith('no-es-uuid', { enabled: false });
    expect(
      screen.getByRole('header', { name: 'No encontramos esta participación' }),
    ).toBeOnTheScreen();
  });

  it('error de red: «Reintentar»', async () => {
    const user = userEvent.setup();
    const refetch = jest.fn();
    given({
      isError: true,
      refetch,
      error: toApiError(0, { code: 'network_error', message: 'x', details: null }),
    });

    await render(<ParticipationScreen />);
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));

    expect(refetch).toHaveBeenCalledTimes(1);
  });

  it('muestra modalidad, estado, intentos con su validación y el mejor validado', async () => {
    given({
      data: participation({
        best_result: 30,
        attempts_used: 1,
        attempts: [attempt({ result_value: 30 })],
      }),
    });

    await render(<ParticipationScreen />);

    expect(screen.getByRole('header', { name: 'Triples seguidos' })).toBeOnTheScreen();
    expect(screen.getByText('Liga')).toBeOnTheScreen();
    expect(screen.getByText(/^En marcha · La semana de Liga se cierra el/)).toBeOnTheScreen();
    expect(screen.getByLabelText('Intentos usados: 1 de 2')).toBeOnTheScreen();
    expect(screen.getByLabelText('Mejor resultado validado: 30 triples')).toBeOnTheScreen();
    expect(screen.getByText('Intento 1 · Pendiente de validar · 30 triples')).toBeOnTheScreen();
    expect(screen.getByText(/Solo cuentan los validados/)).toBeOnTheScreen();
  });

  it('en Liga muestra los puntos y el puesto en el grupo', async () => {
    given({
      data: participation({
        best_result: 30,
        league_points: 110,
        league_rank: 2,
        league_field_size: 4,
      }),
    });

    await render(<ParticipationScreen />);

    expect(screen.getByLabelText('Puntos de Liga: 110')).toBeOnTheScreen();
    expect(screen.getByTestId('league-standing')).toHaveTextContent(/^Vas 2\.º de 4/);
  });

  it('muestra la XP y los diamantes ganados', async () => {
    given({
      data: participation({
        best_result: 30,
        xp_earned: 100,
        diamonds_earned: 47,
        rewards_settle_at: '2026-12-07T23:00:00Z',
        rewards_settled: true,
      }),
    });

    await render(<ParticipationScreen />);

    expect(screen.getByLabelText('Has ganado 100 de experiencia')).toBeOnTheScreen();
    expect(screen.getByLabelText(/Has ganado 47.diamantes/)).toBeOnTheScreen();
  });

  it('validado pero sin cerrar la semana: dice cuándo llegan los diamantes', async () => {
    given({
      data: participation({
        best_result: 30,
        xp_earned: 50,
        rewards_settle_at: '2026-12-07T23:00:00Z',
        rewards_settled: false,
      }),
    });

    await render(<ParticipationScreen />);

    expect(screen.getByLabelText('Diamantes: aún por repartir')).toBeOnTheScreen();
    expect(screen.getByTestId('rewards-pending')).toHaveTextContent(
      'Los diamantes y la XP por puesto se reparten al cerrar la semana, el martes, con la clasificación final.',
    );
  });

  it('sin recompensas aún, no muestra el bloque', async () => {
    given({ data: participation() });

    await render(<ParticipationScreen />);

    expect(screen.queryByTestId('participation-rewards')).toBeNull();
  });

  it('en Libre no hay puntos de Liga', async () => {
    given({ data: participation({ mode: 'free', slot: null, league_week_start: null }) });

    await render(<ParticipationScreen />);

    expect(screen.queryByText('Puntos de Liga')).toBeNull();
    expect(screen.queryByTestId('league-standing')).toBeNull();
  });

  describe('acciones', () => {
    it('con un intento en curso, «Continuar intento» abre la grabación', async () => {
      const user = userEvent.setup();
      given({ data: participationInProgress() });

      await render(<ParticipationScreen />);
      await user.press(screen.getByRole('button', { name: 'Continuar intento' }));

      expect(mockRouter.push).toHaveBeenCalledWith({
        pathname: '/participations/[id]/record',
        params: { id: VALID_ID },
      });
    });

    it('«Empezar intento N/M» usa la clave de la intención y abre la grabación al empezar', async () => {
      const user = userEvent.setup();
      mockStart.mutate.mockImplementation((_input, options) => options.onSuccess());
      given({ data: participation({ attempts_used: 1, attempts: [attempt()] }) });

      await render(<ParticipationScreen />);
      await user.press(screen.getByRole('button', { name: 'Empezar intento 2/2' }));

      const [input] = mockStart.mutate.mock.calls[0];
      expect(input).toMatchObject({ participationId: VALID_ID });
      expect(input.idempotencyKey).toMatch(/^[A-Za-z0-9_-]{8,100}$/);
      expect(mockRouter.push).toHaveBeenCalledWith({
        pathname: '/participations/[id]/record',
        params: { id: VALID_ID },
      });
      expect(
        screen.getByText(/Un intento empezado cuenta aunque no lo termines/),
      ).toBeOnTheScreen();
    });

    it('sin intentos o con la semana cerrada no ofrece empezar y explica por qué', async () => {
      given({ data: participation({ state: 'expired' }) });

      await render(<ParticipationScreen />);

      expect(screen.queryByRole('button', { name: /Empezar intento/ })).not.toBeOnTheScreen();
      expect(screen.getByText(/La semana de Liga terminó/)).toBeOnTheScreen();
    });
  });

  describe('compartir (R29)', () => {
    it('con un resultado validado abre la pieza compartible', async () => {
      const user = userEvent.setup();
      given({ data: participation({ best_result: 30 }) });

      await render(<ParticipationScreen />);
      await user.press(screen.getByRole('button', { name: 'Compartir resultado' }));

      expect(screen.getByTestId('share-sheet')).toHaveTextContent('Triples seguidos: 30 triples');
    });

    it('sin resultado validado no se puede compartir', async () => {
      given({ data: participation({ best_result: null }) });

      await render(<ParticipationScreen />);

      expect(screen.queryByRole('button', { name: 'Compartir resultado' })).toBeNull();
    });
  });
});
