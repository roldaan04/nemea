import type { components } from '@/shared/api/schema';

/** Tipos de temporadas y rankings, generados del OpenAPI. `status` es `string`: puede crecer. */
export type Season = components['schemas']['SeasonResponse'];
export type RankingEntry = components['schemas']['RankingEntry'];
export type Ranking = components['schemas']['RankingResponse'];
export type ChallengeRef = components['schemas']['ChallengeRef'];
export type ScoreItem = components['schemas']['ScoreItem'];
export type ChallengeRanking = components['schemas']['ChallengeRankingResponse'];
export type ChallengeRankingEntry = components['schemas']['ChallengeRankingEntry'];
export type WeekLeaders = components['schemas']['WeekLeadersResponse'];
export type ChallengeLeaders = components['schemas']['ChallengeLeaders'];

/**
 * Pestañas de Ranking (pantallas.md §6). «Amigos»: temporada actual con tus amigos (Fase 7).
 * «Por reto»: clasificación de un reto en una semana de Liga (ADR 0011).
 */
export type RankingTab = 'monthly' | 'allTime' | 'friends' | 'byChallenge';
