import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query';

import { rankingKeys } from '@/features/ranking/api';
import { api, apiRequest } from '@/shared/api/client';

import type {
  BlockedUser,
  CircleScope,
  Friend,
  FriendRequests,
  FriendshipResult,
  GroupDetail,
  GroupInvitePreview,
  GroupInvitesResult,
  GroupList,
  InviteCode,
  PlayerProfile,
} from './types';

/*
 * Amigos, invitaciones, bloqueos y grupos (`/friends*`, `/me/invite-code*`, `/blocks*`,
 * `/groups*`). Límites, permisos y puntos los decide el backend (CLAUDE.md, 3).
 */
export const socialKeys = {
  all: ['social'] as const,
  friends: () => ['social', 'friends'] as const,
  requests: () => ['social', 'requests'] as const,
  player: (ref: PlayerRef) =>
    'userId' in ref
      ? (['social', 'player', 'id', ref.userId] as const)
      : (['social', 'player', 'username', ref.username] as const),
  invite: () => ['social', 'invite'] as const,
  blocks: () => ['social', 'blocks'] as const,
  groups: () => ['social', 'groups'] as const,
  group: (id: string) => ['social', 'group', id] as const,
  groupRanking: (id: string, scope: CircleScope) =>
    ['social', 'group', id, 'ranking', scope] as const,
  groupPreview: (code: string) => ['social', 'group-preview', code] as const,
};

/** Tras cualquier cambio de amistades o grupos: listas y rankings de círculo a refrescar. */
function invalidateSocial(queryClient: QueryClient) {
  void queryClient.invalidateQueries({ queryKey: socialKeys.all });
  void queryClient.invalidateQueries({ queryKey: rankingKeys.friendsAll() });
}

// --- Amigos --------------------------------------------------------------------------------

export function useFriends() {
  return useQuery({
    queryKey: socialKeys.friends(),
    queryFn: () => apiRequest<{ items: Friend[] }>(() => api().GET('/friends')),
    select: (data) => data.items,
  });
}

export function useFriendRequests() {
  return useQuery({
    queryKey: socialKeys.requests(),
    queryFn: () => apiRequest<FriendRequests>(() => api().GET('/friends/requests')),
  });
}

/** Cómo se abre un perfil: por id (amigos, grupos, avisos) o por usuario (rankings). */
export type PlayerRef = { userId: string } | { username: string };

const fetchPlayer = (ref: PlayerRef) =>
  apiRequest<PlayerProfile>(() =>
    'userId' in ref
      ? api().GET('/players/{user_id}', { params: { path: { user_id: ref.userId } } })
      : api().GET('/players/by-username/{username}', {
          params: { path: { username: ref.username } },
        }),
  );

/**
 * Perfil competitivo de cualquier jugador (ADR 0011): puntos, de dónde salen y récords; lo que
 * juega esta semana solo si es de tu círculo. `null` = sin consulta (perfil propio aún cargando).
 */
export function usePlayerProfile(ref: PlayerRef | null) {
  return useQuery({
    queryKey: ref ? socialKeys.player(ref) : ['social', 'player', 'none'],
    queryFn: () => fetchPlayer(ref ?? { username: '' }),
    enabled: ref !== null,
  });
}

export function useSendFriendRequest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (username: string) =>
      apiRequest<FriendshipResult>(() => api().POST('/friends/requests', { body: { username } })),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

export function useAcceptFriendRequest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) =>
      apiRequest<FriendshipResult>(() =>
        api().POST('/friends/requests/{user_id}/accept', { params: { path: { user_id: userId } } }),
      ),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

export function useDropFriendRequest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) =>
      apiRequest<void>(() =>
        api().DELETE('/friends/requests/{user_id}', { params: { path: { user_id: userId } } }),
      ),
    onSettled: () => invalidateSocial(queryClient),
  });
}

export function useRemoveFriend() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) =>
      apiRequest<void>(() =>
        api().DELETE('/friends/{user_id}', { params: { path: { user_id: userId } } }),
      ),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

export function useInviteCode() {
  return useQuery({
    queryKey: socialKeys.invite(),
    queryFn: () => apiRequest<InviteCode>(() => api().GET('/me/invite-code')),
    staleTime: Infinity,
  });
}

export function useRotateInviteCode() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiRequest<InviteCode>(() => api().POST('/me/invite-code/rotate')),
    onSuccess: (invite) => queryClient.setQueryData(socialKeys.invite(), invite),
  });
}

export function useRedeemFriendInvite() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (code: string) =>
      apiRequest<FriendshipResult>(() => api().POST('/friends/invites', { body: { code } })),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

// --- Bloqueos ------------------------------------------------------------------------------

export function useBlocks() {
  return useQuery({
    queryKey: socialKeys.blocks(),
    queryFn: () => apiRequest<{ items: BlockedUser[] }>(() => api().GET('/blocks')),
    select: (data) => data.items,
  });
}

export function useBlockUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) =>
      apiRequest<void>(() => api().POST('/blocks', { body: { user_id: userId } })),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

export function useUnblockUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) =>
      apiRequest<void>(() =>
        api().DELETE('/blocks/{user_id}', { params: { path: { user_id: userId } } }),
      ),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

// --- Grupos --------------------------------------------------------------------------------

export function useGroups() {
  return useQuery({
    queryKey: socialKeys.groups(),
    queryFn: () => apiRequest<GroupList>(() => api().GET('/groups')),
  });
}

export function useGroup(groupId: string) {
  return useQuery({
    queryKey: socialKeys.group(groupId),
    queryFn: () =>
      apiRequest<GroupDetail>(() =>
        api().GET('/groups/{group_id}', { params: { path: { group_id: groupId } } }),
      ),
  });
}

export function useGroupRanking(groupId: string, scope: CircleScope) {
  return useQuery({
    queryKey: socialKeys.groupRanking(groupId, scope),
    queryFn: () =>
      apiRequest(() =>
        api().GET('/groups/{group_id}/ranking', {
          params: { path: { group_id: groupId }, query: { scope } },
        }),
      ),
  });
}

export function useGroupPreview(code: string) {
  return useQuery({
    queryKey: socialKeys.groupPreview(code),
    queryFn: () =>
      apiRequest<GroupInvitePreview>(() =>
        api().GET('/groups/invites/{code}', { params: { path: { code } } }),
      ),
    retry: false,
  });
}

export function useCreateGroup() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) =>
      apiRequest<GroupDetail>(() => api().POST('/groups', { body: { name } })),
    onSuccess: (group) => {
      queryClient.setQueryData(socialKeys.group(group.id), group);
      invalidateSocial(queryClient);
    },
  });
}

export function useJoinGroup() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (code: string) =>
      apiRequest<GroupDetail>(() => api().POST('/groups/join', { body: { code } })),
    onSuccess: (group) => {
      queryClient.setQueryData(socialKeys.group(group.id), group);
      invalidateSocial(queryClient);
    },
  });
}

export function useLeaveGroup() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (groupId: string) =>
      apiRequest<void>(() =>
        api().POST('/groups/{group_id}/leave', { params: { path: { group_id: groupId } } }),
      ),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

export function useDeleteGroup() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (groupId: string) =>
      apiRequest<void>(() =>
        api().DELETE('/groups/{group_id}', { params: { path: { group_id: groupId } } }),
      ),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

export function useRemoveGroupMember(groupId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) =>
      apiRequest<void>(() =>
        api().DELETE('/groups/{group_id}/members/{user_id}', {
          params: { path: { group_id: groupId, user_id: userId } },
        }),
      ),
    onSuccess: () => invalidateSocial(queryClient),
  });
}

export function useRotateGroupCode(groupId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () =>
      apiRequest<GroupDetail>(() =>
        api().POST('/groups/{group_id}/invite-code/rotate', {
          params: { path: { group_id: groupId } },
        }),
      ),
    onSuccess: (group) => queryClient.setQueryData(socialKeys.group(groupId), group),
  });
}

/** Avisa a amigos para que entren al grupo (un aviso por persona y código; lo filtra la API). */
export function useInviteToGroup(groupId: string) {
  return useMutation({
    mutationFn: (userIds: string[]) =>
      apiRequest<GroupInvitesResult>(() =>
        api().POST('/groups/{group_id}/invites', {
          params: { path: { group_id: groupId } },
          body: { user_ids: userIds },
        }),
      ),
  });
}
