import type { components } from '@/shared/api/schema';

/** Reglas del juego en cifras (`GET /rules`), leídas de la misma configuración que aplica la API. */
export type GameRules = components['schemas']['GameRules'];
export type PercentBand = components['schemas']['PercentBand'];
