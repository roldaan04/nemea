import { useQuery } from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';

import type { GameRules } from './types';

/** Las reglas cambian solo con una versión nueva de la API: una hora de caché basta. */
const RULES_STALE_MS = 60 * 60 * 1000;

export const guideKeys = { rules: () => ['guide', 'rules'] as const };

export const fetchGameRules = () => apiRequest<GameRules>(() => api().GET('/rules'));

/** Cifras de la guía «Cómo funciona» (huecos, puntos, monedas, diamantes, XP y niveles). */
export function useGameRules() {
  return useQuery({
    queryKey: guideKeys.rules(),
    queryFn: fetchGameRules,
    staleTime: RULES_STALE_MS,
  });
}
