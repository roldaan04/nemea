import type { components } from '@/shared/api/schema';

/** Tipos sociales generados del OpenAPI (Fase 7). */
export type UserSummary = components['schemas']['UserSummary'];
export type Friend = components['schemas']['FriendItem'];
export type FriendRequest = components['schemas']['FriendRequestItem'];
export type FriendRequests = components['schemas']['FriendRequests'];
export type FriendshipResult = components['schemas']['FriendshipResult'];
export type FriendProfile = components['schemas']['FriendProfile'];
export type InviteCode = components['schemas']['InviteCode'];
export type BlockedUser = components['schemas']['BlockedUser'];
export type GroupSummary = components['schemas']['GroupSummary'];
export type GroupList = components['schemas']['GroupList'];
export type GroupDetail = components['schemas']['GroupDetail'];
export type GroupMember = components['schemas']['GroupMemberItem'];
export type GroupInvitePreview = components['schemas']['GroupInvitePreview'];
export type GroupInvitesResult = components['schemas']['GroupInvitesResult'];

/** Segmentos de la pestaña Amigos (pantallas.md §7). */
export type FriendsTab = 'friends' | 'groups' | 'activity';

/** Ámbito de un ranking de círculo. */
export type CircleScope = 'season' | 'all_time';

/** Perfil de cualquier jugador (ADR 0011). `in_play` nulo si no es de tu círculo. */
export type PlayerProfile = components['schemas']['PlayerProfile'];
export type PlayerRelationship = PlayerProfile['relationship'];
export type InPlayItem = components['schemas']['InPlayItem'];
