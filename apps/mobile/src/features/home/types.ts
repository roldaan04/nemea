import type { ChallengeSummary } from '@/features/challenges/types';
import type { LeagueSlot } from '@/features/league/types';

/**
 * Datos de la pantalla de Inicio. Todas las cifras de negocio (huecos totales, saldos, nivel)
 * llegan del backend: el móvil solo las muestra (CLAUDE.md, regla 3).
 */
export type HomeSummary = {
  user: { firstName: string; level: number };
  wallet: { coins: number; diamonds: number };
  /** `true` si el usuario aún no ha completado ningún reto (estado «primera vez»). */
  isFirstTime: boolean;
  featured: ChallengeSummary[];
  league: {
    slots: LeagueSlot[];
    /** Instante UTC (ISO 8601) en que se reinician los huecos (R4: lo calcula el backend). */
    resetsAt: string;
  };
  recommended: ChallengeSummary[];
};

export type HomeState =
  { status: 'loading' } | { status: 'error' } | { status: 'success'; data: HomeSummary };
