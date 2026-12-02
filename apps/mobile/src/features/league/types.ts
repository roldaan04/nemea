import type { LeagueWeek as ApiLeagueWeek } from '@/features/participations/types';

/** Hueco de Liga de la semana: ocupado por una participación o libre (R2: lo decide el backend). */
export type LeagueSlot =
  | {
      kind: 'used';
      participationId: string;
      challenge: { id: string; title: string; image_url: string | null };
    }
  | { kind: 'free' };

/** Semana de Liga del usuario, lista para pintar. */
export type LeagueWeek = {
  slots: LeagueSlot[];
  /** Instante UTC (ISO 8601) en que se reinician los huecos (R4: lo calcula el backend). */
  resetsAt: string;
};

/** Respuesta de `GET /league/week` → huecos para la UI (el número de huecos lo da la API). */
export function toLeagueWeek(week: ApiLeagueWeek): LeagueWeek {
  return {
    resetsAt: week.resets_at,
    slots: week.slots.map(({ participation }) =>
      participation
        ? {
            kind: 'used',
            participationId: participation.id,
            challenge: {
              id: participation.challenge.id,
              title: participation.challenge.title,
              image_url: participation.challenge.image_url,
            },
          }
        : { kind: 'free' },
    ),
  };
}
