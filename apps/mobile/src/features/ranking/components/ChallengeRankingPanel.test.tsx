import { render, screen, userEvent } from '@testing-library/react-native';

import { useChallengeCatalog } from '@/features/challenges/api';
import { juggling, triples } from '@/features/challenges/__fixtures__/challenges';
import { toApiError } from '@/shared/api/errors';
import { NBSP } from '@/shared/util/format';

import { challengeEntry, challengeRanking } from '../__fixtures__/scores';
import { useChallengeRanking } from '../api';
import { ChallengeRankingPanel } from './ChallengeRankingPanel';

jest.mock('@/features/challenges/api', () => ({ useChallengeCatalog: jest.fn() }));
jest.mock('../api', () => ({ useChallengeRanking: jest.fn() }));

const useCatalog = jest.mocked(useChallengeCatalog);
const useRanking = jest.mocked(useChallengeRanking);

function catalog(overrides: Record<string, unknown> = {}) {
  useCatalog.mockReturnValue({
    isPending: false,
    isError: false,
    data: [triples, juggling],
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

function rankingResult(overrides: Record<string, unknown> = {}) {
  useRanking.mockReturnValue({
    isPending: false,
    isError: false,
    data: challengeRanking(),
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

async function renderPanel(initialChallengeId: string | null = null) {
  const props = { onOpenPlayer: jest.fn(), onBrowseChallenges: jest.fn(), initialChallengeId };
  await render(<ChallengeRankingPanel {...props} />);
  return props;
}

beforeEach(() => jest.clearAllMocks());

describe('ChallengeRankingPanel', () => {
  it('pide solo retos de Liga y, por defecto, la semana en curso del primero', async () => {
    catalog();
    rankingResult();
    await renderPanel();

    expect(useCatalog).toHaveBeenCalledWith('league');
    expect(useRanking).toHaveBeenLastCalledWith(triples.id, null);
    expect(screen.getByRole('tab', { name: triples.title })).toBeSelected();
    expect(screen.getByText('Esta semana')).toBeOnTheScreen();
  });

  it('cada fila: puesto, marca validada y puntos; tocarla abre el perfil', async () => {
    const user = userEvent.setup();
    catalog();
    rankingResult();
    const props = await renderPanel();

    const row = screen.getByRole('button', {
      name: `Posición 1, Ana Pérez, 50${NBSP}sentadillas, 120${NBSP}puntos`,
    });
    expect(screen.getByText(`+120${NBSP}pts`)).toBeOnTheScreen();
    await user.press(row);
    expect(props.onOpenPlayer).toHaveBeenCalledWith('ana');
  });

  it('abre con el reto pedido (desde «Líderes de la semana»)', async () => {
    catalog();
    rankingResult();
    await renderPanel(juggling.id);

    expect(useRanking).toHaveBeenLastCalledWith(juggling.id, null);
    expect(screen.getByRole('tab', { name: juggling.title })).toBeSelected();
  });

  it('elegir otro reto pide su clasificación', async () => {
    const user = userEvent.setup();
    catalog();
    rankingResult();
    await renderPanel();

    await user.press(screen.getByRole('tab', { name: juggling.title }));
    expect(useRanking).toHaveBeenLastCalledWith(juggling.id, null);
  });

  it('semana anterior; la siguiente no existe en la semana en curso', async () => {
    const user = userEvent.setup();
    catalog();
    rankingResult();
    await renderPanel();

    expect(screen.getByRole('button', { name: 'Semana siguiente' })).toBeDisabled();
    await user.press(screen.getByRole('button', { name: 'Semana anterior' }));
    expect(useRanking).toHaveBeenLastCalledWith(triples.id, '2026-11-23');
  });

  it('fuera de la lista, mi fila queda fija abajo', async () => {
    catalog();
    rankingResult({
      data: challengeRanking({
        total_players: 30,
        me: challengeEntry({ rank: 18, username: 'yo', display_name: 'Javi', is_me: true }),
      }),
    });
    await renderPanel();

    expect(screen.getByTestId('my-challenge-rank-row')).toBeOnTheScreen();
  });

  it('semana sin marcas: anima a ser el primero', async () => {
    catalog();
    rankingResult({ data: challengeRanking({ entries: [], total_players: 0 }) });
    await renderPanel();

    expect(screen.getByText('Nadie ha marcado todavía')).toBeOnTheScreen();
  });

  it('sin retos de Liga: lleva al catálogo', async () => {
    const user = userEvent.setup();
    catalog({ data: [] });
    rankingResult({ data: undefined });
    const props = await renderPanel();

    await user.press(screen.getByRole('button', { name: 'Ver retos' }));
    expect(props.onBrowseChallenges).toHaveBeenCalled();
    expect(useRanking).toHaveBeenLastCalledWith(null, null);
  });

  it('error en la clasificación: conserva el selector y permite reintentar', async () => {
    const user = userEvent.setup();
    const refetch = jest.fn();
    catalog();
    rankingResult({
      data: undefined,
      isError: true,
      refetch,
      error: toApiError(0, { code: 'network_error', message: 'x', details: null }),
    });
    await renderPanel();

    expect(screen.getByRole('tab', { name: triples.title })).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(refetch).toHaveBeenCalled();
  });
});
