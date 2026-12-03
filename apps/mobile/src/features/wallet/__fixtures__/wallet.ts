import type { Achievement, Celebration, Movement, PersonalRecord, Wallet } from '../types';

/** Datos de ejemplo con la forma exacta del contrato. Solo para tests (no entran en el bundle). */
export function wallet(overrides: Partial<Wallet> = {}): Wallet {
  return {
    coins: 1240,
    diamonds: 75,
    xp: 250,
    level: 2,
    level_xp: 100,
    next_level_xp: 300,
    league_bonus_total: 450,
    league_bonus_remaining: 300,
    league_week_start: '2026-11-30',
    league_bonus_resets_at: '2026-12-06T23:00:00Z',
    ...overrides,
  };
}

export function movement(overrides: Partial<Movement> = {}): Movement {
  return {
    id: '30000000-0000-4000-8000-000000000001',
    asset: 'coins',
    delta: 50,
    reason: 'weekly_activity',
    created_at: '2026-12-02T11:00:00Z',
    challenge_title: null,
    season_id: null,
    ...overrides,
  };
}

export function achievement(overrides: Partial<Achievement> = {}): Achievement {
  return {
    key: 'first_challenge',
    title: 'Primer reto',
    description: 'Te validan tu primer reto.',
    reward_xp: 50,
    reward_diamonds: 0,
    unlocked_at: null,
    ...overrides,
  };
}

export function record(overrides: Partial<PersonalRecord> = {}): PersonalRecord {
  return {
    challenge_id: '00000000-0000-4000-8000-000000000001',
    challenge_title: 'Triples seguidos',
    unit_label: 'triples',
    metric_kind: 'count',
    best_value: 12,
    achieved_at: '2026-12-02T11:00:00Z',
    ...overrides,
  };
}

export function celebration(overrides: Partial<Celebration> = {}): Celebration {
  return {
    id: '40000000-0000-4000-8000-000000000001',
    kind: 'level_up',
    payload: { level: 3 },
    created_at: '2026-12-02T11:00:00Z',
    ...overrides,
  };
}
