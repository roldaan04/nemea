import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { challengeDetail } from '../__fixtures__/challenges';
import { useChallenge } from '../api';
import { ChallengeDetailScreen } from './ChallengeDetailScreen';

const CHALLENGE_ID = '22222222-2222-4222-8222-222222222222';
const mockParams = { id: CHALLENGE_ID };
const mockRouter = { back: jest.fn(), replace: jest.fn(), canGoBack: jest.fn(() => true) };
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => mockParams,
}));
// El pie (Comenzar / Continuar) tiene sus propios tests en la feature `participations`.
jest.mock('@/features/participations/components/StartChallengeFooter', () => {
  const { Text } = jest.requireActual('react-native');
  return { StartChallengeFooter: () => <Text>pie-de-accion</Text> };
});
jest.mock('../api', () => ({
  ...jest.requireActual('../api'),
  useChallenge: jest.fn(),
}));

type ChallengeResult = ReturnType<typeof useChallenge>;
const useChallengeMock = jest.mocked(useChallenge);

async function renderDetail(overrides: Partial<ChallengeResult>) {
  const result = {
    isPending: false,
    isError: false,
    data: undefined,
    error: null,
    refetch: jest.fn(async () => undefined),
    ...overrides,
  } as unknown as ChallengeResult;
  useChallengeMock.mockReturnValue(result);
  await render(<ChallengeDetailScreen />);
  return result;
}

beforeEach(() => {
  jest.clearAllMocks();
  mockParams.id = CHALLENGE_ID;
});

describe('ChallengeDetailScreen', () => {
  it('pide el reto de la ruta', async () => {
    await renderDetail({ isPending: true });

    expect(useChallengeMock).toHaveBeenCalledWith(CHALLENGE_ID, { enabled: true });
    expect(screen.getByLabelText('Cargando el reto')).toBeOnTheScreen();
  });

  it('404: explica que el reto no está disponible y lleva al catálogo', async () => {
    const user = userEvent.setup();
    await renderDetail({
      isError: true,
      error: toApiError(404, { code: 'challenge_not_found', message: 'x', details: null }),
    });

    expect(
      screen.getByRole('header', { name: 'Este reto no existe o ya no está disponible' }),
    ).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Ver retos' }));

    expect(mockRouter.replace).toHaveBeenCalledWith('/challenges');
  });

  it('otro error: mensaje y «Reintentar»', async () => {
    const user = userEvent.setup();
    const result = await renderDetail({
      isError: true,
      error: toApiError(0, { code: 'network_error', message: 'Sin red', details: null }),
    });

    await user.press(screen.getByRole('button', { name: 'Reintentar' }));

    expect(result.refetch).toHaveBeenCalledTimes(1);
  });

  describe('con datos', () => {
    it('cabecera: modalidad, título, disciplina, dificultad y cifras accesibles', async () => {
      await renderDetail({ data: challengeDetail() });

      expect(screen.getByText('Liga')).toBeOnTheScreen();
      expect(screen.getByRole('header', { name: 'Triples seguidos' })).toBeOnTheScreen();
      expect(screen.getByText('Baloncesto · Difícil')).toBeOnTheScreen();
      expect(screen.getByLabelText('2 intentos')).toBeOnTheScreen();
      expect(screen.getByLabelText('Coste: 150 monedas')).toBeOnTheScreen();
      expect(screen.getByLabelText('Recompensa: de 50 a 200 diamantes')).toBeOnTheScreen();
      expect(screen.getByText(/Puedes jugarlo como reto de Liga/)).toBeOnTheScreen();
    });

    it('«Solo libre»: explica que no puntúa para el ranking', async () => {
      await renderDetail({ data: challengeDetail({ league_eligible: false }) });

      expect(screen.getByText('Solo libre')).toBeOnTheScreen();
      expect(screen.getByText(/no puntúa para el ranking/)).toBeOnTheScreen();
    });

    it('descripción: reglas, fin del intento, validación y seguridad visibles de entrada', async () => {
      await renderDetail({ data: challengeDetail() });

      for (const title of ['Formato', 'Qué cuenta', 'Cuándo termina el intento', 'Reglas']) {
        expect(screen.getByRole('header', { name: title })).toBeOnTheScreen();
      }
      expect(screen.getByRole('header', { name: 'Validación' })).toBeOnTheScreen();
      expect(screen.getByRole('header', { name: 'Seguridad' })).toBeOnTheScreen();
      expect(screen.getByText('•  Pista seca.')).toBeOnTheScreen();
      // Sin límite de tiempo, no se muestra la fila «Tiempo».
      expect(screen.queryByRole('header', { name: 'Tiempo' })).not.toBeOnTheScreen();
    });

    it('muestra la duración cuando el reto la tiene', async () => {
      const base = challengeDetail();
      await renderDetail({
        data: challengeDetail({ metric: { ...base.metric, time_limit_seconds: 60 } }),
      });

      expect(screen.getByRole('header', { name: 'Tiempo' })).toBeOnTheScreen();
      expect(screen.getByText('1 minuto')).toBeOnTheScreen();
    });

    it('técnica: calentamiento y consejos en su pestaña', async () => {
      const user = userEvent.setup();
      await renderDetail({ data: challengeDetail() });

      await user.press(screen.getByRole('tab', { name: 'Técnica' }));

      expect(screen.getByRole('header', { name: 'Calentamiento' })).toBeOnTheScreen();
      expect(screen.getByText('•  Movilidad de hombros.')).toBeOnTheScreen();
      expect(screen.getByText('Repite tu mecánica.')).toBeOnTheScreen();
    });

    it('pinta la acción inferior que decide la feature de participaciones', async () => {
      await renderDetail({ data: challengeDetail() });

      expect(screen.getByText('pie-de-accion')).toBeOnTheScreen();
    });

    it('«Volver» regresa a la pantalla anterior', async () => {
      const user = userEvent.setup();
      await renderDetail({ data: challengeDetail() });

      await user.press(screen.getByRole('button', { name: 'Volver' }));

      expect(mockRouter.back).toHaveBeenCalledTimes(1);
    });

    it('sin historial (enlace directo), «Volver» lleva al catálogo', async () => {
      const user = userEvent.setup();
      mockRouter.canGoBack.mockReturnValueOnce(false);
      await renderDetail({ data: challengeDetail() });

      await user.press(screen.getByRole('button', { name: 'Volver' }));

      expect(mockRouter.replace).toHaveBeenCalledWith('/challenges');
    });
  });

  it('un refresco fallido con el reto ya cargado no sustituye la ficha', async () => {
    // Regresión (auditoría I4): TanStack marca `isError` aunque conserve los datos.
    const detail = challengeDetail();
    await renderDetail({
      isError: true,
      error: toApiError(503, { code: 'auth_unavailable', message: 'x', details: null }),
      data: detail,
    });

    expect(screen.queryByTestId('error-state')).toBeNull();
    expect(screen.getAllByText(detail.title).length).toBeGreaterThan(0);
  });

  it('un id que no es UUID (enlace mal formado) muestra «no existe» sin pedirlo a la API', async () => {
    // Regresión (auditoría M6): la API respondía 422 y «Reintentar» nunca podía funcionar.
    mockParams.id = 'triples-seguidos';
    await renderDetail({ isPending: true });

    expect(useChallengeMock).toHaveBeenCalledWith('triples-seguidos', { enabled: false });
    expect(
      screen.getByRole('header', { name: 'Este reto no existe o ya no está disponible' }),
    ).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Reintentar' })).toBeNull();
  });
});
