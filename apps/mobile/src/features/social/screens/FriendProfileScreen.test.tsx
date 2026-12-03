import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { mutation, user } from '../__fixtures__/social';
import {
  useAcceptFriendRequest,
  useBlockUser,
  useDropFriendRequest,
  useFriendProfile,
  useRemoveFriend,
} from '../api';
import type { FriendProfile } from '../types';
import { FriendProfileScreen } from './FriendProfileScreen';

const mockRouter = { replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => true) };
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => ({ id: '30000000-0000-4000-8000-000000000001' }),
}));
jest.mock('../confirm', () => ({ confirmAction: jest.fn() }));
jest.mock('../api', () => ({
  useFriendProfile: jest.fn(),
  useRemoveFriend: jest.fn(),
  useBlockUser: jest.fn(),
  useAcceptFriendRequest: jest.fn(),
  useDropFriendRequest: jest.fn(),
}));

const ANA = user();

function profile(overrides: Partial<FriendProfile> = {}): FriendProfile {
  return {
    user: ANA,
    relationship: 'friend',
    level: 3,
    season_id: '2026-12',
    season_points: 120,
    all_time_points: 340,
    records: [],
    ...overrides,
  };
}

function given(overrides: Record<string, unknown>) {
  jest.mocked(useFriendProfile).mockReturnValue({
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
  accept = mutation() as unknown as { mutate: jest.Mock };
  decline = mutation() as unknown as { mutate: jest.Mock };
  jest.mocked(useAcceptFriendRequest).mockReturnValue(accept as never);
  jest.mocked(useDropFriendRequest).mockReturnValue(decline as never);
  jest.mocked(useRemoveFriend).mockReturnValue(mutation());
  jest.mocked(useBlockUser).mockReturnValue(mutation());
});

describe('FriendProfileScreen', () => {
  it('amigo: puntos y nivel, con «Quitar amigo» y «Bloquear»', async () => {
    given({ data: profile() });
    await render(<FriendProfileScreen />);

    expect(screen.getByRole('header', { name: ANA.display_name })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Quitar amigo' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Aceptar' })).toBeNull();
  });

  it('quien te ha pedido amistad: ves su perfil y puedes aceptar o rechazar', async () => {
    const u = userEvent.setup();
    given({ data: profile({ relationship: 'incoming_request' }) });
    await render(<FriendProfileScreen />);

    expect(screen.getByTestId('incoming-request')).toHaveTextContent(/Te ha pedido amistad/);
    expect(screen.queryByRole('button', { name: 'Quitar amigo' })).toBeNull();
    await u.press(screen.getByRole('button', { name: 'Aceptar' }));
    await u.press(screen.getByRole('button', { name: 'Rechazar' }));

    expect(accept.mutate).toHaveBeenCalledWith(ANA.user_id);
    expect(decline.mutate).toHaveBeenCalledWith(ANA.user_id, expect.anything());
  });

  it('sin relación: lo explica y lleva a tus amigos', async () => {
    given({
      isError: true,
      error: toApiError(404, { code: 'not_friends', message: 'No sois amigos' }),
    });
    await render(<FriendProfileScreen />);

    expect(screen.getByText('No podéis ver vuestros perfiles')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Ver mis amigos' })).toBeOnTheScreen();
  });
});
