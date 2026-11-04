import type { ChallengeSummary } from '@/features/challenges/types';

/** Hueco de Liga de la semana: ocupado por un reto o libre (R2: el backend decide cuántos hay). */
export type LeagueSlot =
  { kind: 'used'; challenge: Pick<ChallengeSummary, 'id' | 'title' | 'image'> } | { kind: 'free' };
