import type { Ranking, RankingEntry, Season } from '../types';

/** Datos de ejemplo con la forma exacta del contrato. Solo para tests. */
export function season(overrides: Partial<Season> = {}): Season {
  return {
    id: '2026-12',
    starts_at: '2026-11-30T23:00:00Z',
    ends_at: '2026-12-31T23:00:00Z',
    freezes_at: '2027-01-01T23:00:00Z',
    status: 'open',
    ...overrides,
  };
}

export function entry(overrides: Partial<RankingEntry> = {}): RankingEntry {
  return {
    rank: 1,
    username: 'ana',
    display_name: 'Ana Pérez',
    avatar_url: null,
    points: 120,
    participations: 1,
    is_me: false,
    ...overrides,
  };
}

export function ranking(overrides: Partial<Ranking> = {}): Ranking {
  return { season: season(), entries: [], total_players: 0, me: null, ...overrides };
}

/** Cinco jugadores, con el usuario fuera del top que se muestra si `meOutside`. */
export function crowdedRanking(meOutside = false): Ranking {
  const entries = [
    entry({ rank: 1, username: 'ana', display_name: 'Ana Pérez', points: 1240 }),
    entry({ rank: 2, username: 'bea', display_name: 'Bea Ruiz', points: 1100 }),
    entry({ rank: 2, username: 'carla', display_name: 'Carla Gil', points: 1100 }),
    entry({ rank: 4, username: 'dani', display_name: 'Dani Sanz', points: 900 }),
  ];
  const me = entry({ rank: 12, username: 'yo', display_name: 'Javi', points: 300, is_me: true });
  return ranking({
    entries: meOutside ? entries : [...entries.slice(0, 3), { ...entries[3]!, is_me: true }],
    total_players: meOutside ? 12 : 4,
    me: meOutside ? me : { ...entries[3]!, is_me: true },
  });
}
