import type { components } from '@/shared/api/schema';

/**
 * Tipos del catálogo, generados desde el OpenAPI de la API (`npm run api:types`): si el contrato
 * cambia, el móvil deja de compilar.
 *
 * `discipline`, `difficulty` y `metric.kind` son `string` a propósito: la API puede añadir valores
 * y una app ya instalada debe mostrarlos con una etiqueta genérica en vez de romperse.
 */
export type ChallengeSummary = components['schemas']['ChallengeSummary'];
export type ChallengeDetail = components['schemas']['ChallengeDetail'];
export type ChallengePage = components['schemas']['ChallengePage'];
export type ChallengeHighlights = components['schemas']['ChallengeHighlights'];

/** Pestañas filtrables del catálogo (pantallas.md §2). «Mis retos» llega con la Fase 3. */
export type CatalogFilter = 'all' | 'league' | 'soloFree';
