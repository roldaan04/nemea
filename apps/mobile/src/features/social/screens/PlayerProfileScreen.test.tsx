import { render, screen, userEvent, within } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { inPlayItem, mutation, playerProfile } from '../__fixtures__/social';
import {
  useAcceptFriendRequest,
  useBlockUser,
  useDropFriendRequest,
  usePlayerProfile,
  useRemoveFriend,
} from '../api';
import { PlayerProfileScreen } from './PlayerProfileScreen';

const ANA_ID = '30000000-0000-4000-8000-000000000001';
const mockRouter = {
  push: jest.fn(),
  replace: jest.fn(),
  back: jest.fn(),
  canGoBack: jest.fn(() => true),
};
let mockParams: { id?: string; username?: string } = {};
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => mockParams,
}));
jest.mock('../confirm', () => ({ confirmAction: jest.fn() }));
jest.mock('../api', () => ({
  usePlayerProfile: jest.fn(),
  useRemoveFriend: jest.fn(),
  useBlockUser: jest.fn(),
  useAcceptFriendRequest: jest.fn(),
  useDropFriendRequest: jest.fn(),
}));

function given(overrides: Record<string, unknown>) {
  jest.mocked(usePlayerProfile).mockReturnValue({
    isPending: false,
    isError: false,
    isRefetching: false,
    data: undefined,
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

let accept: { mutate: jest.Mock };
let decline: { mutate: jest.Mock };
beforeEach(() => {
  jest.clearAllMocks();
  mockParams = { id: ANA_ID };
  accept = mutation() as unknown as { mutate: jest.Mock };
  decline = mutation() as unknown as { mutate: jest.Mock };
  jest.mocked(useAcceptFriendRequest).mockReturnValue(accept as never);
  jest.mocked(useDropFriendRequest).mockReturnValue(decline as never);
  jest.mocked(useRemoveFriend).mockReturnValue(mutation());
  jest.mocked(useBlockUser).mockReturnValue(mutation());
});

describe('PlayerProfileScreen', () => {
  it('se pide por id (amigos, grupos) o por usuario (rankings)', async () => {
    given({ data: playerProfile() });
    await render(<PlayerProfileScreen />);
    expect(usePlayerProfile).toHaveBeenLastCalledWith({ userId: ANA_ID });

    mockParams = { username: 'ana' };
    await render(<PlayerProfileScreen />);
    expect(usePlayerProfile).toHaveBeenLastCalledWith({ username: 'ana' });
  });

  it('amigo: nivel, puntos y puesto del mes, con «Quitar amigo» y «Bloquear»', async () => {
    given({ data: playerProfile() });
    await render(<PlayerProfileScreen />);

    expect(screen.getByRole('header', { name: 'Ana Pérez' })).toBeOnTheScreen();
    expect(screen.getByLabelText('110 puntos este mes, puesto 4')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Quitar amigo' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Bloquear' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Aceptar' })).toBeNull();
  });

  it('de dónde salen sus puntos: reto, marca, puesto y puntos; abre el reto', async () => {
    const u = userEvent.setup();
    given({ data: playerProfile() });
    await render(<PlayerProfileScreen />);

    expect(screen.getByRole('header', { name: 'Puntos' })).toBeOnTheScreen();
    const row = screen.getByRole('button', { name: /^Sentadillas en 1 min, Esta semana/ });
    expect(row).toHaveAccessibleName(/42.sentadillas, 2\.º de 5, 110 puntos/);
    await u.press(row);

    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/challenges/[id]',
      params: { id: '10000000-0000-4000-8000-000000000001' },
    });
  });

  it('en juego esta semana (su círculo): intentos usados, por validar y puesto', async () => {
    given({ data: playerProfile({ in_play: [inPlayItem()] }) });
    await render(<PlayerProfileScreen />);

    expect(screen.getByText('En juego esta semana')).toBeOnTheScreen();
    expect(screen.getByText('Intentos 1/3 · 1 por validar · 2.º de 5')).toBeOnTheScreen();
    expect(screen.getByText('2 intentos por jugar')).toBeOnTheScreen();
  });

  it('desconocido: solo lectura, sin «En juego» ni acciones', async () => {
    given({
      data: playerProfile({
        relationship: 'none',
        user: { user_id: null, username: 'ana', display_name: 'Ana Pérez', avatar_url: null },
        in_play: null,
      }),
    });
    await render(<PlayerProfileScreen />);

    expect(screen.getByRole('header', { name: 'Puntos' })).toBeOnTheScreen();
    expect(screen.queryByText('En juego esta semana')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Bloquear' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Quitar amigo' })).toBeNull();
  });

  it('compañero de grupo: lo indica y no ofrece acciones de amistad', async () => {
    given({ data: playerProfile({ relationship: 'group_mate' }) });
    await render(<PlayerProfileScreen />);

    expect(screen.getByTestId('relationship-note')).toHaveTextContent('Compartís grupo');
    expect(screen.queryByRole('button', { name: 'Quitar amigo' })).toBeNull();
  });

  it('tu propio perfil: textos en segunda persona y sin acciones', async () => {
    given({ data: playerProfile({ relationship: 'me', season_scores: [] }) });
    await render(<PlayerProfileScreen />);

    expect(screen.getByRole('header', { name: 'Puntos' })).toBeOnTheScreen();
    expect(screen.getByText(/Este mes aún no has puntuado/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Bloquear' })).toBeNull();
  });

  it('quien te ha pedido amistad: puedes aceptar o rechazar', async () => {
    const u = userEvent.setup();
    given({ data: playerProfile({ relationship: 'incoming_request' }) });
    await render(<PlayerProfileScreen />);

    expect(screen.getByTestId('relationship-note')).toHaveTextContent(/Te ha pedido amistad/);
    expect(screen.queryByRole('button', { name: 'Quitar amigo' })).toBeNull();
    await u.press(screen.getByRole('button', { name: 'Aceptar' }));
    await u.press(screen.getByRole('button', { name: 'Rechazar' }));

    expect(accept.mutate).toHaveBeenCalledWith(ANA_ID);
    expect(decline.mutate).toHaveBeenCalledWith(ANA_ID, expect.anything());
  });

  it('jugador inexistente o bloqueado: mensaje propio y vuelta al ranking', async () => {
    const u = userEvent.setup();
    given({
      isError: true,
      error: toApiError(404, { code: 'user_not_found', message: 'x', details: null }),
    });
    await render(<PlayerProfileScreen />);

    expect(screen.getByText('No encontramos a este jugador')).toBeOnTheScreen();
    await u.press(screen.getByRole('button', { name: 'Ver ranking' }));
    expect(mockRouter.replace).toHaveBeenCalledWith('/ranking');
  });

  it('error de red: «Reintentar» vuelve a pedir el perfil', async () => {
    const u = userEvent.setup();
    const refetch = jest.fn();
    given({
      isError: true,
      refetch,
      error: toApiError(0, { code: 'network_error', message: 'x', details: null }),
    });
    await render(<PlayerProfileScreen />);

    await u.press(within(screen.getByTestId('error-state')).getByRole('button'));
    expect(refetch).toHaveBeenCalled();
  });

  it('carga: esqueleto anunciado', async () => {
    given({ isPending: true });
    await render(<PlayerProfileScreen />);

    expect(screen.getByLabelText('Cargando perfil')).toBeOnTheScreen();
  });
});

describe('PlayerProfileScreen · racha y temporadas', () => {
  it('muestra la racha, la mejor racha y las temporadas cerradas', async () => {
    given({
      data: playerProfile({
        streak: { current_weeks: 2, best_weeks: 5 },
        season_history: [
          { season_id: '2026-11', rank: 2, points: 340, participations: 9, total_players: 40 },
        ],
      }),
    });
    await render(<PlayerProfileScreen />);

    expect(screen.getByLabelText(/^Racha: 2\s+semanas de Liga seguidas/)).toBeOnTheScreen();
    expect(screen.getByText('mejor racha')).toBeOnTheScreen();
    expect(screen.getByLabelText(/Noviembre de 2026: 2\.º de 40/)).toBeOnTheScreen();
  });

  it('sin temporadas cerradas ni racha', async () => {
    given({
      data: playerProfile({ streak: { current_weeks: 0, best_weeks: 0 }, season_history: [] }),
    });
    await render(<PlayerProfileScreen />);

    expect(screen.getByText('Sin racha')).toBeOnTheScreen();
    expect(screen.queryByText('mejor racha')).toBeNull();
    expect(
      screen.getByText('Aún no ha cerrado ninguna temporada en el ranking.'),
    ).toBeOnTheScreen();
  });
});
