import { render, screen } from '@testing-library/react-native';

import { useAchievements } from '@/features/wallet/api';
import { ApiError } from '@/shared/api/errors';
import { APP_NAME } from '@/shared/brand';

import { rules } from '../__fixtures__/rules';
import { useGameRules } from '../api';
import { GuideScreen } from './GuideScreen';

jest.mock('expo-router', () => ({
  useRouter: () => ({ back: jest.fn(), canGoBack: () => true, replace: jest.fn() }),
  useLocalSearchParams: () => ({ section: 'diamonds' }),
}));
jest.mock('../api', () => ({ useGameRules: jest.fn() }));
jest.mock('@/features/wallet/api', () => ({ useAchievements: jest.fn() }));

const achievement = {
  key: 'first_challenge',
  title: 'Primer reto',
  description: 'Completa tu primer reto validado',
  reward_xp: 50,
  unlocked_at: null,
};

describe('GuideScreen', () => {
  beforeEach(() => {
    jest.mocked(useAchievements).mockReturnValue({ data: [achievement] } as never);
  });

  it('muestra todas las secciones con los logros', async () => {
    jest.mocked(useGameRules).mockReturnValue({ data: rules, isPending: false } as never);
    await render(<GuideScreen />);
    expect(screen.getByText(`Cómo funciona ${APP_NAME}`)).toBeOnTheScreen();
    for (const title of ['Liga y huecos', 'Monedas', 'Diamantes', 'Gratis y Premium']) {
      expect(screen.getByText(title)).toBeOnTheScreen();
    }
    expect(screen.getByText('Primer reto')).toBeOnTheScreen();
  });

  it('carga y error con reintento', async () => {
    jest.mocked(useGameRules).mockReturnValue({ isPending: true } as never);
    const { rerender } = await render(<GuideScreen />);
    expect(screen.getByLabelText('Cargando la guía')).toBeOnTheScreen();

    const refetch = jest.fn();
    jest.mocked(useGameRules).mockReturnValue({
      isPending: false,
      isError: true,
      error: new ApiError(0, { code: 'network_error', message: 'x' }),
      data: undefined,
      refetch,
    } as never);
    await rerender(<GuideScreen />);
    expect(screen.getByTestId('error-state')).toBeOnTheScreen();
  });
});
