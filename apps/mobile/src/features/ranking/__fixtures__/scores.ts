import type { ChallengeRanking, ChallengeRankingEntry, ChallengeRef, ScoreItem } from '../types';

/** Datos de ejemplo con la forma exacta del contrato (ADR 0011). Solo para tests. */
export function challengeRef(overrides: Partial<ChallengeRef> = {}): ChallengeRef {
  return {
    id: '10000000-0000-4000-8000-000000000001',
    slug: 'sentadillas-1-min',
    title: 'Sentadillas en 1 min',
    unit_label: 'sentadillas',
    metric_kind: 'count',
    better: 'higher',
    ...overrides,
  };
}

export function scoreItem(overrides: Partial<ScoreItem> = {}): ScoreItem {
  return {
    challenge: challengeRef(),
    league_week_start: '2026-11-30',
    best_result: 42,
    rank: 2,
    field_size: 5,
    points: 110,
    ...overrides,
  };
}

export function challengeEntry(
  overrides: Partial<ChallengeRankingEntry> = {},
): ChallengeRankingEntry {
  return {
    rank: 1,
    username: 'ana',
    display_name: 'Ana Pérez',
    avatar_url: null,
    best_result: 50,
    points: 120,
    is_me: false,
    ...overrides,
  };
}

export function challengeRanking(overrides: Partial<ChallengeRanking> = {}): ChallengeRanking {
  return {
    challenge: challengeRef(),
    week_start: '2026-11-30',
    is_current_week: true,
    previous_week: '2026-11-23',
    next_week: null,
    entries: [challengeEntry()],
    total_players: 1,
    me: null,
    ...overrides,
  };
}
