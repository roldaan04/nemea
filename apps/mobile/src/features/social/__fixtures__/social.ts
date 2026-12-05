import { challengeRef, scoreItem } from '@/features/ranking/__fixtures__/scores';

import type { GroupInvitePreview, InPlayItem, PlayerProfile, UserSummary } from '../types';

/** Datos de ejemplo con la forma exacta del contrato. Solo para tests. */
export function user(overrides: Partial<UserSummary> = {}): UserSummary {
  return {
    user_id: '30000000-0000-4000-8000-000000000001',
    username: 'ana',
    display_name: 'Ana Pérez',
    avatar_url: null,
    ...overrides,
  };
}

export function groupPreview(overrides: Partial<GroupInvitePreview> = {}): GroupInvitePreview {
  return {
    group_id: '40000000-0000-4000-8000-000000000001',
    name: 'Los del barrio',
    owner: user(),
    member_count: 4,
    max_members: 50,
    is_member: false,
    ...overrides,
  };
}

/** Mutación de TanStack simulada con lo que leen los componentes. */
export function mutation(overrides: Record<string, unknown> = {}) {
  return {
    mutate: jest.fn(),
    reset: jest.fn(),
    isPending: false,
    isError: false,
    error: null,
    data: undefined,
    variables: undefined,
    ...overrides,
  } as never;
}

export function inPlayItem(overrides: Partial<InPlayItem> = {}): InPlayItem {
  return {
    challenge: challengeRef(),
    mode: 'league',
    state: 'active',
    attempts_used: 1,
    max_attempts: 3,
    pending_validation: 1,
    best_result: 42,
    league_rank: 2,
    league_field_size: 5,
    league_points: 110,
    closes_at: null,
    ...overrides,
  };
}

export function playerProfile(overrides: Partial<PlayerProfile> = {}): PlayerProfile {
  const { user_id, username, display_name, avatar_url } = user();
  return {
    user: { user_id, username, display_name, avatar_url },
    relationship: 'friend',
    level: 3,
    season_id: '2026-12',
    season_points: 110,
    season_rank: 4,
    all_time_points: 340,
    season_scores: [scoreItem()],
    league_week_start: '2026-11-30',
    in_play: [inPlayItem()],
    records: [],
    season_history: [],
    streak: { current_weeks: 2, best_weeks: 5 },
    ...overrides,
  };
}
