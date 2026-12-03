import type { GroupInvitePreview, UserSummary } from '../types';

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
