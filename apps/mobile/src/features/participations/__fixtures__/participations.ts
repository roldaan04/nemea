import type { Attempt, ChallengeAvailability, LeagueWeek, Participation } from '../types';

/** Datos de ejemplo con la forma exacta del contrato. Solo para tests (no entran en el bundle). */
export function attempt(overrides: Partial<Attempt> = {}): Attempt {
  return {
    id: '10000000-0000-4000-8000-000000000001',
    number: 1,
    status: 'submitted',
    result_value: 30,
    started_at: '2026-12-02T11:00:00Z',
    submitted_at: '2026-12-02T11:03:00Z',
    abandoned_at: null,
    has_video: true,
    video_duration_ms: 30_000,
    validation_status: 'pending',
    validated_value: null,
    rejection_reason: null,
    reviewed_at: null,
    ...overrides,
  };
}

export function participation(overrides: Partial<Participation> = {}): Participation {
  return {
    id: '20000000-0000-4000-8000-000000000001',
    challenge: {
      id: '00000000-0000-4000-8000-000000000001',
      slug: 'triples-seguidos',
      title: 'Triples seguidos',
      unit_label: 'triples',
      image_url: 'https://media.test/challenges/triples-seguidos.jpg',
    },
    mode: 'league',
    state: 'active',
    league_week_start: '2026-11-30',
    slot: 1,
    closes_at: '2026-12-06T23:00:00Z',
    max_attempts: 2,
    metric_kind: 'count',
    better: 'higher',
    best_result: null,
    league_points: null,
    league_rank: null,
    league_field_size: null,
    xp_earned: 0,
    diamonds_earned: 0,
    rewards_settle_at: null,
    rewards_settled: false,
    created_at: '2026-12-02T10:00:00Z',
    completed_at: null,
    attempts: [],
    attempts_used: 0,
    attempt_in_progress_id: null,
    ...overrides,
  };
}

/** Participación con un intento en curso (para «Continuar intento»). */
export function participationInProgress(overrides: Partial<Participation> = {}): Participation {
  const current = attempt({
    id: '10000000-0000-4000-8000-000000000009',
    status: 'in_progress',
    result_value: null,
    submitted_at: null,
    has_video: false,
    video_duration_ms: null,
    validation_status: null,
  });
  return participation({
    attempts: [current],
    attempts_used: 1,
    attempt_in_progress_id: current.id,
    ...overrides,
  });
}

export function availability(
  overrides: Partial<ChallengeAvailability> = {},
): ChallengeAvailability {
  return {
    challenge_id: '00000000-0000-4000-8000-000000000001',
    league: { available: true, reason: null },
    free: { available: true, reason: null },
    league_slots_used: 1,
    league_slots_total: 3,
    league_resets_at: '2026-12-06T23:00:00Z',
    open_participations: [],
    entry_cost_coins: 100,
    coins: 500,
    ...overrides,
  };
}

export function leagueWeek(overrides: Partial<LeagueWeek> = {}): LeagueWeek {
  return {
    week_start: '2026-11-30',
    starts_at: '2026-11-29T23:00:00Z',
    resets_at: '2026-12-06T23:00:00Z',
    slots_total: 3,
    slots_used: 1,
    slots: [
      { slot: 1, participation: participation() },
      { slot: 2, participation: null },
      { slot: 3, participation: null },
    ],
    ...overrides,
  };
}
