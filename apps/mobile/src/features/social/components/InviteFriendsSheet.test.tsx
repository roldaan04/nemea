import { render, screen, userEvent } from '@testing-library/react-native';

import { mutation, user } from '../__fixtures__/social';
import { useFriends, useInviteToGroup } from '../api';
import type { Friend, GroupDetail } from '../types';
import { invitableFriends, InviteFriendsSheet } from './InviteFriendsSheet';

jest.mock('../api', () => ({ useFriends: jest.fn(), useInviteToGroup: jest.fn() }));

const ME = user();
const BEA = user({
  user_id: '30000000-0000-4000-8000-000000000002',
  username: 'bea',
  display_name: 'Bea Ruiz',
});
const CRIS = user({
  user_id: '30000000-0000-4000-8000-000000000003',
  username: 'cris',
  display_name: 'Cris Gil',
});
const SINCE = '2026-12-01T10:00:00Z';

const friend = (summary: Friend['user']): Friend => ({ user: summary, level: 2, since: SINCE });

const GROUP: GroupDetail = {
  id: 'g1',
  name: 'Keloke',
  invite_code: 'ABCD2345',
  invite_path: '/join/ABCD2345',
  is_owner: true,
  member_count: 2,
  max_members: 50,
  members: [
    { user: ME, is_owner: true, joined_at: SINCE },
    { user: CRIS, is_owner: false, joined_at: SINCE },
  ],
};

function givenFriends(friends: Friend[]) {
  jest.mocked(useFriends).mockReturnValue({ isPending: false, data: friends } as never);
}

describe('InviteFriendsSheet', () => {
  it('solo ofrece amigos que aún no están en el grupo', () => {
    expect(
      invitableFriends([friend(BEA), friend(CRIS)], GROUP).map((f) => f.user.username),
    ).toEqual(['bea']);
  });

  it('elige amigos y les envía el aviso', async () => {
    const u = userEvent.setup();
    const invite = mutation();
    jest.mocked(useInviteToGroup).mockReturnValue(invite);
    givenFriends([friend(BEA), friend(CRIS)]);
    await render(<InviteFriendsSheet group={GROUP} onClose={jest.fn()} />);

    expect(screen.queryByRole('checkbox', { name: /Cris Gil/ })).toBeNull();
    expect(screen.queryByRole('button', { name: /Invitar a/ })).toBeNull();
    await u.press(screen.getByRole('checkbox', { name: 'Bea Ruiz, @bea' }));
    await u.press(screen.getByRole('button', { name: /Invitar a 1.amigo/ }));

    expect((invite as unknown as { mutate: jest.Mock }).mutate).toHaveBeenCalledWith([BEA.user_id]);
  });

  it('tras enviar dice a cuántos ha llegado, o que ya lo tenían', async () => {
    givenFriends([friend(BEA)]);
    jest
      .mocked(useInviteToGroup)
      .mockReturnValue(mutation({ isSuccess: true, data: { invited: [] } }));
    await render(<InviteFriendsSheet group={GROUP} onClose={jest.fn()} />);

    expect(screen.getByText(/Ya tenían tu aviso con el código actual/)).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Hecho' })).toBeOnTheScreen();
  });

  it('sin amigos fuera del grupo lo explica', async () => {
    jest.mocked(useInviteToGroup).mockReturnValue(mutation());
    givenFriends([friend(CRIS)]);
    await render(<InviteFriendsSheet group={GROUP} onClose={jest.fn()} />);

    expect(screen.getByText('Todos tus amigos ya están en el grupo.')).toBeOnTheScreen();
  });
});
