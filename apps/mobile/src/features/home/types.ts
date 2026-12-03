import type { ChallengeSummary } from '@/features/challenges/types';
import type { HeaderBalances } from '@/features/home/components/HomeHeader';
import type { LeagueWeek } from '@/features/league/types';

/**
 * Datos de Inicio: saludo con nivel y saldos, huecos de Liga de la semana y retos (destacados y
 * recomendados) de la API. Nunca datos inventados.
 */
export type HomeData = {
  displayName: string;
  featured: ChallengeSummary[];
  recommended: ChallengeSummary[];
  /** Nulo mientras carga o si falla: Inicio no se bloquea por la Liga. */
  league: LeagueWeek | null;
  /** Nivel y saldos; nulo mientras carga o si falla. */
  balances: HeaderBalances | null;
};

export type HomeState =
  { status: 'loading' } | { status: 'error' } | { status: 'success'; data: HomeData };
