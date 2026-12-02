import { act, fireEvent, render, screen } from '@testing-library/react-native';

import { Photo, PHOTO_RETRY_DELAYS_MS } from './Photo';

const URI = 'https://media.test/challenges/triples-seguidos.jpg';
// La foto es decorativa (oculta a lectores de pantalla): hay que incluir elementos ocultos.
const photo = () => screen.getByTestId('photo', { includeHiddenElements: true });

async function failAndWait(delay: number) {
  await fireEvent(photo(), 'error', { nativeEvent: { error: 'HTTP 404' } });
  await act(async () => {
    jest.advanceTimersByTime(delay);
  });
}

beforeEach(() => jest.useFakeTimers());
afterEach(() => jest.useRealTimers());

describe('Photo', () => {
  it('si la foto falla, monta la imagen de nuevo tras una espera (regresión de Inicio)', async () => {
    await render(<Photo source={{ uri: URI }} testID="photo" />);
    const first = photo();

    await fireEvent(first, 'error', { nativeEvent: { error: 'HTTP 404' } });
    await act(async () => {
      jest.advanceTimersByTime(PHOTO_RETRY_DELAYS_MS[0] - 1);
    });
    expect(photo()).toBe(first);

    await act(async () => {
      jest.advanceTimersByTime(1);
    });
    expect(photo()).not.toBe(first);
  });

  it('deja de reintentar al agotar las esperas', async () => {
    await render(<Photo source={{ uri: URI }} testID="photo" />);
    for (const delay of PHOTO_RETRY_DELAYS_MS) {
      await failAndWait(delay);
    }
    const last = photo();

    await failAndWait(120_000);

    expect(photo()).toBe(last);
  });

  it('sin error no se vuelve a montar', async () => {
    await render(<Photo source={{ uri: URI }} testID="photo" />);
    const first = photo();

    await act(async () => {
      jest.advanceTimersByTime(120_000);
    });

    expect(photo()).toBe(first);
  });
});
