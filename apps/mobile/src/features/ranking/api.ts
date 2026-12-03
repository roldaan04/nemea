import { useQuery } from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';

import type { Ranking } from './types';

/*
 * Temporadas y rankings (`/rankings/*`). Los puntos los calcula el backend (R18–R21); el móvil
 * solo los muestra (CLAUDE.md, 3).
 */
export const RANKING_LIMIT = 50;

export const rankingKeys = {
  all: ['ranking'] as const,
  season: () => ['ranking', 'season', 'current'] as const,
  allTime: () => ['ranking', 'all-time'] as const,
  friendsAll: () => ['ranking', 'friends'] as const,
  friends: (scope: 'season' | 'all_time') => ['ranking', 'friends', scope] as const,
};

export const fetchSeasonRanking = () =>
  apiRequest<Ranking>(() =>
    api().GET('/rankings/season', { params: { query: { limit: RANKING_LIMIT } } }),
  );

export const fetchAllTimeRanking = () =>
  apiRequest<Ranking>(() =>
    api().GET('/rankings/all-time', { params: { query: { limit: RANKING_LIMIT } } }),
  );

export const fetchFriendsRanking = (scope: 'season' | 'all_time') =>
  apiRequest<Ranking>(() =>
    api().GET('/rankings/friends', { params: { query: { scope, limit: RANKING_LIMIT } } }),
  );

/** Tú y tus amigos con los mismos puntos de Liga (R19, Fase 7): temporada actual o histórico. */
export function useFriendsRanking(scope: 'season' | 'all_time', enabled = true) {
  return useQuery({
    queryKey: rankingKeys.friends(scope),
    queryFn: () => fetchFriendsRanking(scope),
    enabled,
  });
}

/** Ranking de la temporada actual (incluye la temporada, con su estado y fechas). */
export function useSeasonRanking(enabled = true) {
  return useQuery({ queryKey: rankingKeys.season(), queryFn: fetchSeasonRanking, enabled });
}

/** Ranking histórico: suma de todas las temporadas (R19). */
export function useAllTimeRanking(enabled = true) {
  return useQuery({ queryKey: rankingKeys.allTime(), queryFn: fetchAllTimeRanking, enabled });
}
