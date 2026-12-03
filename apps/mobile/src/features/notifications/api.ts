import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';

import type { ActivityItem, ActivityPage } from './types';

/*
 * Feed de actividad (`/me/activity*`) y registro de dispositivos (`/me/push-tokens`). Los avisos
 * los crea el backend en la misma transacción que el hecho (outbox, ADR 0008).
 */
export const ACTIVITY_PAGE_SIZE = 30;
/** El contador de la pestaña se refresca solo cada minuto (y al volver a la app). */
const UNREAD_REFETCH_MS = 60_000;

export const activityKeys = {
  all: ['activity'] as const,
  feed: () => ['activity', 'feed'] as const,
  unread: () => ['activity', 'unread'] as const,
};

export const fetchActivityPage = (cursor: string | null) =>
  apiRequest<ActivityPage>(() =>
    api().GET('/me/activity', {
      params: { query: { limit: ACTIVITY_PAGE_SIZE, cursor: cursor ?? undefined } },
    }),
  );

/** Avisos paginados; `data` es la lista aplanada, más recientes primero. */
export function useActivity(enabled = true) {
  return useInfiniteQuery({
    queryKey: activityKeys.feed(),
    queryFn: ({ pageParam }) => fetchActivityPage(pageParam),
    initialPageParam: null as string | null,
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    select: (data): ActivityItem[] => data.pages.flatMap((page) => page.items),
    enabled,
  });
}

export function useUnreadActivity(enabled = true) {
  return useQuery({
    queryKey: activityKeys.unread(),
    queryFn: () => apiRequest<{ unread_count: number }>(() => api().GET('/me/activity/unread')),
    select: (data) => data.unread_count,
    refetchInterval: UNREAD_REFETCH_MS,
    enabled,
  });
}

/** Marca todo como leído (al abrir el feed). Optimista: el distintivo desaparece al momento. */
export function useMarkActivityRead() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiRequest<void>(() => api().POST('/me/activity/read')),
    onMutate: () => {
      queryClient.setQueryData(activityKeys.unread(), { unread_count: 0 });
    },
    onSettled: () => void queryClient.invalidateQueries({ queryKey: activityKeys.all }),
  });
}

export const registerPushToken = (token: string, platform: 'ios' | 'android') =>
  apiRequest<void>(() => api().POST('/me/push-tokens', { body: { token, platform } }));

export const unregisterPushToken = (token: string) =>
  apiRequest<void>(() => api().DELETE('/me/push-tokens/{token}', { params: { path: { token } } }));
