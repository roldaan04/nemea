import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';
import { NBSP } from '@/shared/util/format';

import { challengeEntry, challengeRef } from '../__fixtures__/scores';
import { useWeekLeaders } from '../api';
import type { ChallengeLeaders } from '../types';
import { WeekLeaders, leaderName } from './WeekLeaders';

jest.mock('../api', () => ({ useWeekLeaders: jest.fn() }));

const PULLUPS = challengeRef({
  id: '10000000-0000-4000-8000-000000000002',
  title: 'Dominadas',
  unit_label: 'dominadas',
});

function item(overrides: Partial<ChallengeLeaders> = {}): ChallengeLeaders {
  return { challenge: challengeRef(), leaders: [], total_players: 0, me: null, ...overrides };
}

function given(overrides: Record<string, unknown>) {
  jest.mocked(useWeekLeaders).mockReturnValue({
    isPending: false,
    isError: false,
    data: undefined,
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

beforeEach(() => jest.clearAllMocks());

describe('leaderName', () => {
  it('uno, empatados o nadie', () => {
    expect(leaderName(item({ leaders: [challengeEntry()] }))).toBe('Ana Pérez');
    expect(
      leaderName(item({ leaders: [challengeEntry(), challengeEntry({ username: 'bea' })] })),
    ).toBe('Ana Pérez y 1 más');
    expect(leaderName(item())).toBeNull();
  });
});

describe('WeekLeaders', () => {
  it('cada reto: líder, marca y tu puesto; sin marcas invita a estrenarlo', async () => {
    const user = userEvent.setup();
    const onOpenChallenge = jest.fn();
    given({
      data: {
        week_start: '2026-11-30',
        is_current_week: true,
        items: [
          item({
            challenge: PULLUPS,
            leaders: [challengeEntry({ best_result: 5, display_name: 'Roldan04' })],
            total_players: 2,
            me: challengeEntry({ rank: 2, best_result: 3, is_me: true }),
          }),
          item(),
        ],
      },
    });
    await render(<WeekLeaders onOpenChallenge={onOpenChallenge} />);

    const card = screen.getByRole('button', {
      name: `Dominadas: va primero Roldan04 con 5${NBSP}dominadas. Tú: 2.º de 2`,
    });
    expect(
      screen.getByRole('button', {
        name: 'Sentadillas en 1 min: nadie ha marcado esta semana. ¿Te estrenas tú?',
      }),
    ).toBeOnTheScreen();
    await user.press(card);
    expect(onOpenChallenge).toHaveBeenCalledWith(PULLUPS.id);
  });

  it('sin tu marca: cuántos juegan', async () => {
    given({
      data: {
        week_start: '2026-11-30',
        is_current_week: true,
        items: [item({ leaders: [challengeEntry()], total_players: 4 })],
      },
    });
    await render(<WeekLeaders onOpenChallenge={jest.fn()} />);

    expect(screen.getByRole('button', { name: /4.jugadores$/ })).toBeOnTheScreen();
  });

  it('sin retos de Liga, no ocupa sitio', async () => {
    given({ data: { week_start: '2026-11-30', is_current_week: true, items: [] } });
    await render(<WeekLeaders onOpenChallenge={jest.fn()} />);

    expect(screen.queryByText('Líderes de la semana')).toBeNull();
  });

  it('error: mensaje y «Reintentar»; carga: esqueleto', async () => {
    const user = userEvent.setup();
    const refetch = jest.fn();
    given({
      isError: true,
      refetch,
      error: toApiError(0, { code: 'network_error', message: 'x', details: null }),
    });
    await render(<WeekLeaders onOpenChallenge={jest.fn()} />);
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(refetch).toHaveBeenCalled();

    given({ isPending: true });
    await render(<WeekLeaders onOpenChallenge={jest.fn()} />);
    expect(screen.getByLabelText('Cargando líderes')).toBeOnTheScreen();
  });
});
