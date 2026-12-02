import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { attempt, participation } from '../__fixtures__/participations';
import { useParticipation } from '../api';
import { ParticipationScreen } from './ParticipationScreen';

const VALID_ID = '20000000-0000-4000-8000-000000000001';
const mockParams = { id: VALID_ID };
const mockRouter = { back: jest.fn(), replace: jest.fn(), canGoBack: jest.fn(() => true) };
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => mockParams,
}));
jest.mock('../api', () => ({ useParticipation: jest.fn() }));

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

  it('muestra modalidad, estado, intentos y mejor resultado provisional', async () => {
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
    expect(screen.getByLabelText('Mejor resultado: 30 triples')).toBeOnTheScreen();
    expect(screen.getByText('Intento 1 · Registrado · 30 triples')).toBeOnTheScreen();
    expect(screen.getByText(/Resultado provisional/)).toBeOnTheScreen();
  });
});
