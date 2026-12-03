import { render, screen, userEvent } from '@testing-library/react-native';

import { mutation, user } from '../__fixtures__/social';
import { useAcceptFriendRequest, useDropFriendRequest } from '../api';
import { RequestsSection } from './RequestsSection';

jest.mock('../api', () => ({
  useAcceptFriendRequest: jest.fn(),
  useDropFriendRequest: jest.fn(),
}));

const ANA = user();
const BEA = user({
  user_id: '30000000-0000-4000-8000-000000000002',
  username: 'bea',
  display_name: 'Bea Ruiz',
});
const AT = '2026-12-20T10:00:00Z';

const onOpen = jest.fn();
let accept: { mutate: jest.Mock };
let drop: { mutate: jest.Mock };
beforeEach(() => {
  accept = mutation() as unknown as { mutate: jest.Mock };
  drop = mutation() as unknown as { mutate: jest.Mock };
  jest.mocked(useAcceptFriendRequest).mockReturnValue(accept as never);
  jest.mocked(useDropFriendRequest).mockReturnValue(drop as never);
});

describe('RequestsSection', () => {
  it('sin solicitudes no pinta nada', async () => {
    await render(<RequestsSection onOpen={onOpen} requests={{ incoming: [], outgoing: [] }} />);

    expect(screen.toJSON()).toBeNull();
  });

  it('recibidas: aceptar o rechazar', async () => {
    const u = userEvent.setup();
    await render(
      <RequestsSection
        onOpen={onOpen}
        requests={{ incoming: [{ user: ANA, created_at: AT }], outgoing: [] }}
      />,
    );

    expect(screen.getByText('Te quieren de rival')).toBeOnTheScreen();
    await u.press(screen.getByRole('button', { name: 'Aceptar' }));
    await u.press(screen.getByRole('button', { name: 'Rechazar' }));

    expect(accept.mutate).toHaveBeenCalledWith(ANA.user_id);
    expect(drop.mutate).toHaveBeenCalledWith(ANA.user_id);
  });

  it('recibidas: tocar a quien la envía abre su perfil', async () => {
    const u = userEvent.setup();
    await render(
      <RequestsSection
        onOpen={onOpen}
        requests={{ incoming: [{ user: ANA, created_at: AT }], outgoing: [] }}
      />,
    );

    await u.press(screen.getByRole('button', { name: `${ANA.display_name}, @${ANA.username}` }));

    expect(onOpen).toHaveBeenCalledWith(ANA.user_id);
  });

  it('enviadas: cancelar', async () => {
    const u = userEvent.setup();
    await render(
      <RequestsSection
        onOpen={onOpen}
        requests={{ incoming: [], outgoing: [{ user: BEA, created_at: AT }] }}
      />,
    );

    expect(screen.getByText('Esperando respuesta')).toBeOnTheScreen();
    await u.press(screen.getByRole('button', { name: 'Cancelar' }));

    expect(drop.mutate).toHaveBeenCalledWith(BEA.user_id);
  });
});
