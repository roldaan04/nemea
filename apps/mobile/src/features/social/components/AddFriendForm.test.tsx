import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { mutation, user } from '../__fixtures__/social';
import { useSendFriendRequest } from '../api';
import { AddFriendForm } from './AddFriendForm';

jest.mock('../api', () => ({ useSendFriendRequest: jest.fn() }));

beforeEach(() => jest.clearAllMocks());

describe('AddFriendForm', () => {
  it('envía el nombre exacto sin «@» ni espacios', async () => {
    const send = mutation();
    jest.mocked(useSendFriendRequest).mockReturnValue(send);
    const u = userEvent.setup();
    await render(<AddFriendForm />);

    expect(screen.getByRole('button', { name: 'Enviar solicitud' })).toBeDisabled();
    await u.type(screen.getByLabelText('Añadir por nombre de usuario'), ' @ana ');
    await u.press(screen.getByRole('button', { name: 'Enviar solicitud' }));

    expect((send as { mutate: jest.Mock }).mutate).toHaveBeenCalledWith('ana', expect.anything());
  });

  it('confirma la solicitud enviada', async () => {
    jest
      .mocked(useSendFriendRequest)
      .mockReturnValue(mutation({ data: { status: 'pending', user: user() } }));
    await render(<AddFriendForm />);

    expect(screen.getByText('Solicitud enviada a @ana.')).toBeOnTheScreen();
  });

  it('si el otro ya te lo había pedido, quedáis como amigos', async () => {
    jest
      .mocked(useSendFriendRequest)
      .mockReturnValue(mutation({ data: { status: 'accepted', user: user() } }));
    await render(<AddFriendForm />);

    expect(screen.getByText('Ya sois amigos con @ana.')).toBeOnTheScreen();
  });

  it('muestra el error de la API', async () => {
    const error = toApiError(404, {
      code: 'user_not_found',
      message: 'No existe nadie con ese nombre de usuario.',
      details: null,
    });
    jest.mocked(useSendFriendRequest).mockReturnValue(mutation({ isError: true, error }));
    await render(<AddFriendForm />);

    expect(screen.getByText('No existe nadie con ese nombre de usuario.')).toBeOnTheScreen();
  });
});
