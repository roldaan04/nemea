import { render, screen } from '@testing-library/react-native';

import { useChallengeHighlights } from '@/features/challenges/api';
import { triples } from '@/features/challenges/__fixtures__/challenges';
import { useMe } from '@/features/profile/api';
import { ApiError } from '@/shared/api/errors';

import { HomeScreen } from './HomeScreen';

jest.mock('expo-router', () => ({ useRouter: () => ({ navigate: jest.fn(), push: jest.fn() }) }));
jest.mock('@/features/challenges/api', () => ({ useChallengeHighlights: jest.fn() }));
jest.mock('@/features/profile/api', () => ({ useMe: jest.fn() }));

const offline = new ApiError(0, { code: 'network_error', message: 'x' });

describe('HomeScreen', () => {
  beforeEach(() => {
    jest.mocked(useMe).mockReturnValue({ data: { display_name: 'Ana' } } as never);
  });

  it('un refresco fallido con los retos ya cargados no sustituye Inicio', async () => {
    // Regresión (auditoría I4): TanStack marca `isError` aunque conserve los datos.
    jest.mocked(useChallengeHighlights).mockReturnValue({
      isPending: false,
      isError: true,
      error: offline,
      data: { featured: [triples], recommended: [] },
      refetch: jest.fn(),
    } as never);

    await render(<HomeScreen />);

    expect(screen.queryByTestId('error-state')).toBeNull();
    expect(screen.getByTestId('featured-carousel')).toBeOnTheScreen();
  });

  it('si la primera carga falla, muestra el error', async () => {
    jest.mocked(useChallengeHighlights).mockReturnValue({
      isPending: false,
      isError: true,
      error: offline,
      data: undefined,
      refetch: jest.fn(),
    } as never);

    await render(<HomeScreen />);

    expect(screen.getByTestId('error-state')).toBeOnTheScreen();
  });
});
