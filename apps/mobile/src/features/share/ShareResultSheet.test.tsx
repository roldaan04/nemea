import { render, screen, userEvent } from '@testing-library/react-native';

import { shareText } from '@/features/social/share';

import { shareCardImage } from './capture';
import { ShareResultSheet } from './ShareResultSheet';

jest.mock('./capture', () => ({ shareCardImage: jest.fn() }));
jest.mock('@/features/social/share', () => ({ shareText: jest.fn(() => Promise.resolve()) }));

const RESULT = {
  username: 'javi',
  challengeId: 'c1',
  challengeTitle: 'Toques de balón',
  result: '217 toques',
};

async function renderSheet() {
  const onClose = jest.fn();
  await render(<ShareResultSheet result={RESULT} displayName="Javi" onClose={onClose} />);
  return { onClose };
}

beforeEach(() => jest.clearAllMocks());

describe('ShareResultSheet (R29)', () => {
  it('previsualiza la pieza con el reto, el resultado y quién lo hizo', async () => {
    await renderSheet();

    const card = screen.getByTestId('share-card');
    expect(card).toHaveTextContent(/Toques de balón/);
    expect(card).toHaveTextContent(/217 toques/);
    expect(card).toHaveTextContent(/Javi/);
  });

  it('comparte la imagen capturada', async () => {
    const user = userEvent.setup();
    jest.mocked(shareCardImage).mockResolvedValue(true);
    await renderSheet();

    await user.press(screen.getByRole('button', { name: 'Compartir imagen' }));

    expect(shareCardImage).toHaveBeenCalledTimes(1);
    expect(screen.queryByText(/No hemos podido preparar la imagen/)).toBeNull();
  });

  it('si no se puede compartir la imagen, ofrece el texto', async () => {
    const user = userEvent.setup();
    jest.mocked(shareCardImage).mockResolvedValue(false);
    await renderSheet();

    await user.press(screen.getByRole('button', { name: 'Compartir imagen' }));

    expect(await screen.findByText(/No hemos podido preparar la imagen/)).toBeOnTheScreen();
  });

  it('el texto lleva el enlace al reto', async () => {
    const user = userEvent.setup();
    await renderSheet();

    await user.press(screen.getByRole('button', { name: 'Compartir texto con enlace' }));

    expect(shareText).toHaveBeenCalledWith(expect.stringContaining('://challenges/c1'));
  });

  it('cerrar', async () => {
    const user = userEvent.setup();
    const { onClose } = await renderSheet();

    await user.press(screen.getByRole('button', { name: 'Cerrar' }));

    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
