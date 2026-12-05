import type { GameRules } from '../types';

/** Lo que devuelve `GET /rules` con economy-v2 y r21-v1. */
export const rules: GameRules = {
  economy_version: 'economy-v2',
  league: {
    slots_per_week: 3,
    week_starts: 'lunes 00:00',
    timezone: 'Europe/Madrid',
    settlement_delay_hours: 24,
  },
  scoring: {
    version: 'r21-v1',
    podium: [120, 110, 105],
    bands: [
      { top_percent: 5, value: 95 },
      { top_percent: 10, value: 90 },
      { top_percent: 20, value: 80 },
      { top_percent: 50, value: 50 },
      { top_percent: 70, value: 30 },
    ],
    minimum: 1,
  },
  season: {
    validation_grace_days: 1,
    end_xp_first: 1000,
    end_xp_podium: 500,
    end_xp_bands: [
      { top_percent: 10, value: 300 },
      { top_percent: 50, value: 150 },
    ],
    end_xp_rest: 50,
  },
  coins: { welcome: 500, weekly: 450, weekly_activity: 50 },
  diamonds: {
    formula: 'mínimo del reto + (máximo − mínimo) · puntos / 120',
    top_points: 120,
    free_weekly_cap: 200,
    shop_available: false,
  },
  xp: {
    base: 50,
    league_podium: [50, 35, 25],
    league_bands: [
      { top_percent: 10, value: 15 },
      { top_percent: 50, value: 5 },
    ],
    level_step: 100,
    level_thresholds: [0, 100, 300, 600, 1000, 1500, 2100, 2800, 3600, 4500],
  },
};
