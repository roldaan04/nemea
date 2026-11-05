import type { ChallengeSummary } from '@/features/challenges/types';

/**
 * Datos de Inicio en la Fase 2: saludo y retos (destacados y recomendados) de la API.
 * Nivel, saldos y huecos de Liga se muestran cuando existan en la API (Fases 3 y 5): nunca con
 * datos inventados.
 */
export type HomeData = {
  displayName: string;
  featured: ChallengeSummary[];
  recommended: ChallengeSummary[];
};

export type HomeState =
  { status: 'loading' } | { status: 'error' } | { status: 'success'; data: HomeData };
