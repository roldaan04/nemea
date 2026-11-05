import type { ChallengeSummary } from '@/features/challenges/types';

/** Hueco de Liga de la semana: ocupado por un reto o libre (R2: el backend decide cuántos hay). */
export type LeagueSlot =
  | { kind: 'used'; challenge: Pick<ChallengeSummary, 'id' | 'title' | 'image_url'> }
  | { kind: 'free' };

/** Semana de Liga del usuario (llegará de la API en la Fase 3). */
export type LeagueWeek = {
  slots: LeagueSlot[];
  /** Instante UTC (ISO 8601) en que se reinician los huecos (R4: lo calcula el backend). */
  resetsAt: string;
};
