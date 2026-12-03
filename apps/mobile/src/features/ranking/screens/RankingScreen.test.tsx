import { render, screen, userEvent } from '@testing-library/react-native';

import { ApiError } from '@/shared/api/errors';

import { crowdedRanking, ranking } from '../__fixtures__/rankings';
import { useAllTimeRanking, useFriendsRanking, useSeasonRanking } from '../api';
import { RankingScreen } from './RankingScreen';

const mockParams: { tab?: string } = {};
const mockNavigate = jest.fn();
jest.mock('expo-router', () => ({
  useRouter: () => ({ navigate: mockNavigate }),
  useLocalSearchParams: () => mockParams,
}));
jest.mock('../api', () => ({
  useSeasonRanking: jest.fn(),
  useAllTimeRanking: jest.fn(),
  useFriendsRanking: jest.fn(),
}));

const offline = new ApiError(0, { code: 'network_error', message: 'x' });
const query = (overrides: Record<string, unknown>) =>
  ({
    data: undefined,
    isError: false,
    isRefetching: false,
    refetch: jest.fn(),
    ...overrides,
  }) as never;

beforeEach(() => {
  jest.clearAllMocks();
  delete mockParams.tab;
  jest.mocked(useFriendsRanking).mockReturnValue(query({}));
});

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

  it('`?tab=friends` (aviso «te han superado») abre Amigos y solo pide ese ranking', async () => {
    mockParams.tab = 'friends';
    jest.mocked(useSeasonRanking).mockReturnValue(query({}));
    jest.mocked(useAllTimeRanking).mockReturnValue(query({}));
    jest.mocked(useFriendsRanking).mockReturnValue(query({ data: crowdedRanking() }));

    await render(<RankingScreen />);

    expect(useFriendsRanking).toHaveBeenLastCalledWith('season', true);
    expect(useSeasonRanking).toHaveBeenLastCalledWith(false);
    expect(screen.getByRole('tab', { name: 'Amigos', selected: true })).toBeOnTheScreen();
    expect(screen.getByTestId('podium')).toBeOnTheScreen();
  });

  it('Amigos sin amigos lleva a invitar', async () => {
    const user = userEvent.setup();
    mockParams.tab = 'friends';
    jest.mocked(useSeasonRanking).mockReturnValue(query({}));
    jest.mocked(useAllTimeRanking).mockReturnValue(query({}));
    jest.mocked(useFriendsRanking).mockReturnValue(query({ data: ranking({ total_players: 1 }) }));

    await render(<RankingScreen />);
    await user.press(screen.getByRole('button', { name: 'Invitar amigos' }));

    expect(mockNavigate).toHaveBeenCalledWith('/friends');
  });
});
