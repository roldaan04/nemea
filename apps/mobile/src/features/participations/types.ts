import type { components } from '@/shared/api/schema';

/**
 * Tipos de Liga y participaciones, generados del OpenAPI. `state`, `status` y `reason` son
 * `string`: la API puede añadir valores (p. ej. validación en la Fase 4) sin romper apps instaladas.
 */
export type Participation = components['schemas']['ParticipationResponse'];
export type Attempt = components['schemas']['AttemptResponse'];
export type ParticipationPage = components['schemas']['ParticipationPage'];
export type LeagueWeek = components['schemas']['LeagueWeekResponse'];
export type ChallengeAvailability = components['schemas']['ChallengeAvailability'];
export type ParticipationMode = Participation['mode'];
/** Filtro de «Mis retos». */
export type ParticipationStateFilter = 'active' | 'finished';
export type VideoUploadTicket = components['schemas']['VideoUploadResponse'];
export type VideoContentType = components['schemas']['VideoUploadCreate']['content_type'];
