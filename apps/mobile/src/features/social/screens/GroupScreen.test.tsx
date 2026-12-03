import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { crowdedRanking } from '@/features/ranking/__fixtures__/rankings';

import { mutation, user } from '../__fixtures__/social';
import { confirmAction } from '../confirm';
import {
  useDeleteGroup,
  useGroup,
  useGroupRanking,
  useLeaveGroup,
  useRemoveGroupMember,
  useRotateGroupCode,
} from '../api';
import type { GroupDetail } from '../types';
import { GroupScreen } from './GroupScreen';

const mockRouter = { replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => true) };
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => ({ id: 'g1' }),
}));
jest.mock('../confirm', () => ({ confirmAction: jest.fn() }));
jest.mock('../share', () => ({ shareText: jest.fn(), copyText: jest.fn() }));
jest.mock('../api', () => ({
  useGroup: jest.fn(),
  useGroupRanking: jest.fn(),
  useRotateGroupCode: jest.fn(),
  useRemoveGroupMember: jest.fn(),
  useLeaveGroup: jest.fn(),
  useDeleteGroup: jest.fn(),
  useFriends: jest.fn(() => ({ isPending: true })),
  useInviteToGroup: jest.fn(() => ({ isSuccess: false, isError: false, isPending: false })),
}));

const OWNER = user();
const MEMBER = user({
  user_id: '30000000-0000-4000-8000-000000000002',
  username: 'bea',
  display_name: 'Bea Ruiz',
});
const JOINED = '2026-12-01T10:00:00Z';

function detail(overrides: Partial<GroupDetail> = {}): GroupDetail {
  return {
    id: 'g1',
    name: 'Los del barrio',
    invite_code: 'ABCD2345',
    invite_path: '/join/ABCD2345',
    is_owner: true,
    member_count: 2,
    max_members: 50,
    members: [
      { user: OWNER, is_owner: true, joined_at: JOINED },
      { user: MEMBER, is_owner: false, joined_at: JOINED },
    ],
    ...overrides,
  };
}

function givenGroup(overrides: Record<string, unknown>) {
  jest.mocked(useGroup).mockReturnValue({
    isPending: false,
    isError: false,
    data: undefined,
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

let kick: { mutate: jest.Mock };
beforeEach(() => {
  jest.clearAllMocks();
  kick = mutation() as unknown as { mutate: jest.Mock };
  jest.mocked(useRotateGroupCode).mockReturnValue(mutation());
  jest.mocked(useLeaveGroup).mockReturnValue(mutation());
  jest.mocked(useDeleteGroup).mockReturnValue(mutation());
  jest.mocked(useRemoveGroupMember).mockReturnValue(kick as never);
  jest.mocked(useGroupRanking).mockReturnValue({
    data: crowdedRanking(),
    isError: false,
    isRefetching: false,
    refetch: jest.fn(),
  } as never);
});

describe('GroupScreen (R28)', () => {
  it('grupo inexistente o expulsado: lo explica', async () => {
    givenGroup({
      isError: true,
      error: toApiError(404, { code: 'group_not_found', message: 'x', details: null }),
    });
    await render(<GroupScreen />);

    expect(screen.getByText('Este grupo ya no está')).toBeOnTheScreen();
  });

  it('el creador ve ranking, invitación y puede expulsar, regenerar el código y borrar', async () => {
    const u = userEvent.setup();
    givenGroup({ data: detail() });
    await render(<GroupScreen />);

    expect(screen.getByRole('header', { name: 'Los del barrio' })).toBeOnTheScreen();
    expect(screen.getByText('2 de 50 miembros')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Nuevo código' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Borrar grupo' })).toBeOnTheScreen();
    expect(screen.getAllByRole('button', { name: 'Expulsar' })).toHaveLength(1);

    await u.press(screen.getByRole('button', { name: 'Expulsar' }));
    jest.mocked(confirmAction).mock.calls[0]?.[0].onConfirm();
    expect(kick.mutate).toHaveBeenCalledWith(MEMBER.user_id);
  });

  it('un miembro solo puede compartir la invitación y salir', async () => {
    givenGroup({ data: detail({ is_owner: false }) });
    await render(<GroupScreen />);

    expect(screen.getByRole('button', { name: 'Compartir invitación' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Salir del grupo' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Nuevo código' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Borrar grupo' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Expulsar' })).toBeNull();
  });

  it('cualquier miembro puede abrir «Invitar amigos»', async () => {
    const u = userEvent.setup();
    givenGroup({ data: detail({ is_owner: false }) });
    await render(<GroupScreen />);

    await u.press(screen.getByRole('button', { name: 'Invitar amigos' }));

    expect(screen.getByRole('header', { name: 'Invitar amigos' })).toBeOnTheScreen();
  });

  it('el ranking pide el periodo elegido', async () => {
    const u = userEvent.setup();
    givenGroup({ data: detail() });
    await render(<GroupScreen />);
    expect(useGroupRanking).toHaveBeenLastCalledWith('g1', 'season');

    await u.press(screen.getByRole('tab', { name: 'Histórico' }));

    expect(useGroupRanking).toHaveBeenLastCalledWith('g1', 'all_time');
  });
});
