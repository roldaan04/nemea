import { render, screen, userEvent } from '@testing-library/react-native';

import { useLeagueWeek } from '@/features/participations/api';

import { ApiError } from '@/shared/api/errors';

import { crowdedRanking, ranking } from '../__fixtures__/rankings';
import { challengeEntry, challengeRef } from '../__fixtures__/scores';
import { useAllTimeRanking, useFriendsRanking, useSeasonRanking, useWeekLeaders } from '../api';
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
  useWeekLeaders: jest.fn(),
}));
jest.mock('@/features/participations/api', () => ({ useLeagueWeek: jest.fn() }));
jest.mock('../components/ChallengeRankingPanel', () => {
  const { Text: MockText } = jest.requireActual<typeof import('react-native')>('react-native');
  return {
    ChallengeRankingPanel: ({ initialChallengeId }: { initialChallengeId: string | null }) => (
      <MockText>{`Por reto: ${initialChallengeId ?? 'primero'}`}</MockText>
    ),
  };
});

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
  jest.mocked(useLeagueWeek).mockReturnValue(query({ data: { slots_used: 1, slots_total: 3 } }));
  jest.mocked(useWeekLeaders).mockReturnValue(
    query({
      data: {
        week_start: '2026-11-30',
        is_current_week: true,
        items: [
          { challenge: challengeRef(), leaders: [challengeEntry()], total_players: 1, me: null },
        ],
      },
    }),
  );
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

  it('Mensual: «Tu temporada» con tus huecos de Liga y «Jugar reto de Liga» abre Liga', async () => {
    const user = userEvent.setup();
    jest.mocked(useSeasonRanking).mockReturnValue(query({ data: crowdedRanking() }));
    jest.mocked(useAllTimeRanking).mockReturnValue(query({}));
    await render(<RankingScreen />);

    expect(screen.getByLabelText('Retos de Liga esta semana: 1 de 3 usados')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Jugar reto de Liga' }));
    expect(mockNavigate).toHaveBeenCalledWith('/challenges?tab=league');
  });

  it('tocar un líder de la semana abre «Por reto» con ese reto', async () => {
    const user = userEvent.setup();
    jest.mocked(useSeasonRanking).mockReturnValue(query({ data: crowdedRanking() }));
    jest.mocked(useAllTimeRanking).mockReturnValue(query({}));
    await render(<RankingScreen />);

    await user.press(screen.getByRole('button', { name: /^Sentadillas en 1 min: va primero/ }));

    expect(screen.getByRole('tab', { name: 'Por reto' })).toBeSelected();
    expect(screen.getByText(`Por reto: ${challengeRef().id}`)).toBeOnTheScreen();
  });
});
