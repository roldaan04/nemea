import type { components } from '@/shared/api/schema';

/** Tipos de temporadas y rankings, generados del OpenAPI. `status` es `string`: puede crecer. */
export type Season = components['schemas']['SeasonResponse'];
export type RankingEntry = components['schemas']['RankingEntry'];
export type Ranking = components['schemas']['RankingResponse'];

/** Pestañas de Ranking (pantallas.md §6). «Amigos»: temporada actual con tus amigos (Fase 7). */
export type RankingTab = 'monthly' | 'allTime' | 'friends';
