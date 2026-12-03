import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';

import type { Achievement, Celebration, Movement, PersonalRecord, Wallet } from './types';

/*
 * Monedero y progresión (`/me/wallet*`, `/me/achievements`, `/me/records`, `/me/celebrations`).
 * Saldos, nivel y recompensas los decide el backend (CLAUDE.md, 3): el móvil solo los muestra.
 */
export const MOVEMENTS_PAGE_SIZE = 30;

export const walletKeys = {
  all: ['wallet'] as const,
  wallet: () => ['wallet', 'balance'] as const,
  movements: () => ['wallet', 'movements'] as const,
  achievements: () => ['wallet', 'achievements'] as const,
  records: () => ['wallet', 'records'] as const,
  celebrations: () => ['wallet', 'celebrations'] as const,
};

/** Tras algo que puede mover saldos (entrar en un reto, una validación): todo a refrescar. */
export function invalidateWallet(queryClient: QueryClient) {
  void queryClient.invalidateQueries({ queryKey: walletKeys.all });
}

export const fetchWallet = () => apiRequest<Wallet>(() => api().GET('/me/wallet'));

/** Monedas, diamantes, XP/nivel y bonus de Liga de la semana. */
export function useWallet() {
  return useQuery({ queryKey: walletKeys.wallet(), queryFn: fetchWallet });
}

export const fetchMovementsPage = (cursor: string | null) =>
  apiRequest<{ items: Movement[]; next_cursor: string | null }>(() =>
    api().GET('/me/wallet/movements', {
      params: { query: { limit: MOVEMENTS_PAGE_SIZE, cursor: cursor ?? undefined } },
    }),
  );

/** Movimientos del monedero paginados. `data` es la lista aplanada, más recientes primero. */
export function useMovements() {
  return useInfiniteQuery({
    queryKey: walletKeys.movements(),
    queryFn: ({ pageParam }) => fetchMovementsPage(pageParam),
    initialPageParam: null as string | null,
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    select: (data): Movement[] => data.pages.flatMap((page) => page.items),
  });
}

export const fetchAchievements = () =>
  apiRequest<{ items: Achievement[] }>(() => api().GET('/me/achievements'));

export function useAchievements() {
  return useQuery({
    queryKey: walletKeys.achievements(),
    queryFn: fetchAchievements,
    select: (data) => data.items,
  });
}

export const fetchRecords = () =>
  apiRequest<{ items: PersonalRecord[] }>(() => api().GET('/me/records'));

export function useRecords() {
  return useQuery({
    queryKey: walletKeys.records(),
    queryFn: fetchRecords,
    select: (data) => data.items,
  });
}

export const fetchCelebrations = () =>
  apiRequest<{ items: Celebration[] }>(() => api().GET('/me/celebrations'));

/** Celebraciones pendientes (récords, logros, niveles, cierres). Se reconsultan al volver a la app. */
export function useCelebrations(enabled = true) {
  return useQuery({
    queryKey: walletKeys.celebrations(),
    queryFn: fetchCelebrations,
    select: (data) => data.items,
    enabled,
  });
}

/** Marca una celebración como vista (idempotente en la API) y la quita de la cola local. */
export function useMarkCelebrationSeen() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      apiRequest<void>(() =>
        api().POST('/me/celebrations/{celebration_id}/seen', {
          params: { path: { celebration_id: id } },
        }),
      ),
    onMutate: (id) => {
      queryClient.setQueryData<{ items: Celebration[] }>(walletKeys.celebrations(), (old) =>
        old ? { items: old.items.filter((item) => item.id !== id) } : old,
      );
    },
  });
}
