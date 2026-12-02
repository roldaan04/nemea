import type { ChallengeSummary } from '@/features/challenges/types';
import type { LeagueWeek } from '@/features/league/types';

/**
 * Datos de Inicio: saludo, huecos de Liga de la semana y retos (destacados y recomendados) de la
 * API. Nivel y saldos se muestran cuando existan en la API (Fases 5 y 6): nunca datos inventados.
 */
export type HomeData = {
  displayName: string;
  featured: ChallengeSummary[];
  recommended: ChallengeSummary[];
  /** Nulo mientras carga o si falla: Inicio no se bloquea por la Liga. */
  league: LeagueWeek | null;
};

export type HomeState =
  { status: 'loading' } | { status: 'error' } | { status: 'success'; data: HomeData };
