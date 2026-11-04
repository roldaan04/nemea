import { render } from '@testing-library/react-native';
import { useFonts } from 'expo-font';
import * as SplashScreen from 'expo-splash-screen';

import RootLayout from '../app/_layout';

jest.mock('expo-font', () => ({ useFonts: jest.fn() }));
jest.mock('expo-splash-screen', () => ({
  preventAutoHideAsync: jest.fn(() => Promise.resolve(true)),
  hide: jest.fn(),
}));
jest.mock('expo-router', () => {
  const actual = jest.requireActual('expo-router');
  return { ...actual, Stack: () => null };
});

const mockedUseFonts = jest.mocked(useFonts);

describe('RootLayout', () => {
  beforeEach(() => jest.clearAllMocks());

  it('mantiene el splash y no renderiza mientras cargan las fuentes', async () => {
    mockedUseFonts.mockReturnValue([false, null]);

    const { toJSON } = await render(<RootLayout />);

    expect(toJSON()).toBeNull();
    expect(SplashScreen.hide).not.toHaveBeenCalled();
  });

  it('oculta el splash cuando las fuentes están listas', async () => {
    mockedUseFonts.mockReturnValue([true, null]);

    await render(<RootLayout />);

    expect(SplashScreen.hide).toHaveBeenCalledTimes(1);
  });

  it('no bloquea la app si las fuentes fallan: avisa y continúa', async () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    mockedUseFonts.mockReturnValue([false, new Error('font load failed')]);

    await render(<RootLayout />);

    expect(SplashScreen.hide).toHaveBeenCalledTimes(1);
    expect(warn).toHaveBeenCalled();
    warn.mockRestore();
  });
});
