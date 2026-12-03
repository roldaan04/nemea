import { render, screen, userEvent } from '@testing-library/react-native';

import { ApiError } from '@/shared/api/errors';

import { crowdedRanking, ranking } from '../__fixtures__/rankings';
import { useAllTimeRanking, useSeasonRanking } from '../api';
import { RankingScreen } from './RankingScreen';

jest.mock('expo-router', () => ({ useRouter: () => ({ navigate: jest.fn() }) }));
jest.mock('../api', () => ({ useSeasonRanking: jest.fn(), useAllTimeRanking: jest.fn() }));

const offline = new ApiError(0, { code: 'network_error', message: 'x' });
const query = (overrides: Record<string, unknown>) =>
  ({
    data: undefined,
    isError: false,
    isRefetching: false,
    refetch: jest.fn(),
    ...overrides,
  }) as never;

describe('RankingScreen', () => {
  it('pide solo el ranking de la pestaña visible', async () => {
    const user = userEvent.setup();
    jest.mocked(useSeasonRanking).mockReturnValue(query({ data: ranking() }));
    jest.mocked(useAllTimeRanking).mockReturnValue(query({ data: crowdedRanking() }));

    await render(<RankingScreen />);
    expect(useSeasonRanking).toHaveBeenLastCalledWith(true);
    expect(useAllTimeRanking).toHaveBeenLastCalledWith(false);

    await user.press(screen.getByRole('tab', { name: 'Histórico' }));

    expect(useAllTimeRanking).toHaveBeenLastCalledWith(true);
    expect(screen.getByTestId('podium')).toBeOnTheScreen();
  });

  it('un refresco fallido con datos no sustituye el ranking', async () => {
    jest
      .mocked(useSeasonRanking)
      .mockReturnValue(query({ data: crowdedRanking(), isError: true, error: offline }));
    jest.mocked(useAllTimeRanking).mockReturnValue(query({}));

    await render(<RankingScreen />);

    expect(screen.queryByTestId('error-state')).toBeNull();
    expect(screen.getByTestId('podium')).toBeOnTheScreen();
  });

  it('si la primera carga falla, muestra el error', async () => {
    jest.mocked(useSeasonRanking).mockReturnValue(query({ isError: true, error: offline }));
    jest.mocked(useAllTimeRanking).mockReturnValue(query({}));

    await render(<RankingScreen />);

    expect(screen.getByTestId('error-state')).toBeOnTheScreen();
  });
});
