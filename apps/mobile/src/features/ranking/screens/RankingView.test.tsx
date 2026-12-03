import { render, screen, userEvent } from '@testing-library/react-native';

import { NBSP } from '@/shared/util/format';

import { crowdedRanking, ranking } from '../__fixtures__/rankings';
import { RankingView, type RankingViewProps } from './RankingView';

const NOW = new Date('2026-12-20T12:00:00Z');

async function renderView(overrides: Partial<RankingViewProps> = {}) {
  const props: RankingViewProps = {
    tab: 'monthly',
    onChangeTab: jest.fn(),
    state: { status: 'loading' },
    now: NOW,
    onRetry: jest.fn(),
    onBrowseChallenges: jest.fn(),
    onInviteFriends: jest.fn(),
    refresh: { refreshing: false, onRefresh: jest.fn() },
    ...overrides,
  };
  await render(<RankingView {...props} />);
  return { props };
}

describe('RankingView', () => {
  it('carga con esqueletos', async () => {
    await renderView();
    await screen.findByTestId('ranking-loading');

    expect(screen.getByLabelText('Cargando ranking')).toBeOnTheScreen();
  });

  it('error con «Reintentar»', async () => {
    const user = userEvent.setup();
    const { props } = await renderView({ state: { status: 'error' } });

    await user.press(await screen.findByRole('button', { name: 'Reintentar' }));

    expect(props.onRetry).toHaveBeenCalledTimes(1);
  });

  it('temporada vacía: explica y lleva a los retos', async () => {
    const user = userEvent.setup();
    const { props } = await renderView({ state: { status: 'success', ranking: ranking() } });

    expect(await screen.findByText('La temporada acaba de empezar')).toBeOnTheScreen();
    expect(screen.getByTestId('season-header')).toHaveTextContent(
      'Temporada Diciembre de 2026 · Quedan 12 días',
    );
    await user.press(screen.getByRole('button', { name: 'Ver retos' }));
    expect(props.onBrowseChallenges).toHaveBeenCalledTimes(1);
  });

  it('podio con empates y el resto en filas; mi fila resaltada en la lista', async () => {
    await renderView({ state: { status: 'success', ranking: crowdedRanking() } });

    expect(await screen.findByTestId('podium')).toBeOnTheScreen();
    expect(screen.getByLabelText('Posición 1, Ana Pérez, 1.240 puntos')).toBeOnTheScreen();
    expect(screen.getByLabelText('Posición 2, Bea Ruiz, 1.100 puntos')).toBeOnTheScreen();
    expect(screen.getByLabelText('Posición 2, Carla Gil, 1.100 puntos')).toBeOnTheScreen();
    expect(screen.getByLabelText('Posición 4, Tú, 900 puntos')).toBeOnTheScreen();
    expect(screen.queryByTestId('my-rank-row')).toBeNull();
  });

  it('fuera del top, mi fila queda fija abajo', async () => {
    await renderView({ state: { status: 'success', ranking: crowdedRanking(true) } });

    expect(await screen.findByTestId('my-rank-row')).toHaveProp(
      'accessibilityLabel',
      `Posición 12, Tú, 300${NBSP}puntos`,
    );
  });

  it('histórico sin cabecera de temporada', async () => {
    await renderView({
      tab: 'allTime',
      state: { status: 'success', ranking: { ...crowdedRanking(), season: null } },
    });

    expect(await screen.findByTestId('podium')).toBeOnTheScreen();
    expect(screen.queryByTestId('season-header')).toBeNull();
  });

  it('amigos sin amigos: invita', async () => {
    const user = userEvent.setup();
    const me = { ...crowdedRanking().me!, rank: 1 };
    const { props } = await renderView({
      tab: 'friends',
      state: { status: 'success', ranking: ranking({ entries: [me], total_players: 1, me }) },
    });

    expect(await screen.findByText('Compite con los tuyos')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Invitar amigos' }));
    expect(props.onInviteFriends).toHaveBeenCalledTimes(1);
  });

  it('amigos con amigos: muestra el ranking del círculo', async () => {
    await renderView({ tab: 'friends', state: { status: 'success', ranking: crowdedRanking() } });

    expect(await screen.findByTestId('podium')).toBeOnTheScreen();
    expect(screen.queryByText('Compite con los tuyos')).toBeNull();
  });

  it('cambiar de pestaña', async () => {
    const user = userEvent.setup();
    const { props } = await renderView();

    await user.press(await screen.findByRole('tab', { name: 'Histórico' }));

    expect(props.onChangeTab).toHaveBeenCalledWith('allTime');
  });
});
