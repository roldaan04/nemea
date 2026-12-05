import { useQuery } from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';

import type { ChallengeRanking, Ranking, WeekLeaders } from './types';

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
  challenge: (challengeId: string, week: string | null) =>
    ['ranking', 'challenge', challengeId, week ?? 'current'] as const,
  leaders: () => ['ranking', 'leaders', 'current'] as const,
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

export const fetchChallengeRanking = (challengeId: string, week: string | null) =>
  apiRequest<ChallengeRanking>(() =>
    api().GET('/rankings/challenges/{challenge_id}', {
      params: {
        path: { challenge_id: challengeId },
        query: { limit: RANKING_LIMIT, ...(week ? { week } : {}) },
      },
    }),
  );

/**
 * Clasificación de un reto en una semana de Liga (ADR 0011): el grupo que reparte los puntos,
 * con la mejor marca validada de cada jugador. `week` nulo = semana en curso.
 */
export function useChallengeRanking(challengeId: string | null, week: string | null) {
  return useQuery({
    queryKey: rankingKeys.challenge(challengeId ?? '', week),
    queryFn: () => fetchChallengeRanking(challengeId ?? '', week),
    enabled: challengeId !== null,
  });
}

export const fetchWeekLeaders = () =>
  apiRequest<WeekLeaders>(() => api().GET('/rankings/challenges/leaders'));

/**
 * Líderes de la semana en curso (ADR 0011): para cada reto de Liga, quién va primero, cuántos
 * tienen marca validada y tu puesto.
 */
export function useWeekLeaders() {
  return useQuery({ queryKey: rankingKeys.leaders(), queryFn: fetchWeekLeaders });
}
