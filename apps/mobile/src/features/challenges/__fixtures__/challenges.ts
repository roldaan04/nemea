import type { ChallengeDetail, ChallengeSummary } from '../types';

/**
 * Retos de ejemplo para tests, con la forma exacta del contrato de la API. Solo los importan
 * tests: no forman parte del bundle de la app.
 */
export function challengeSummary(overrides: Partial<ChallengeSummary> = {}): ChallengeSummary {
  return {
    id: '00000000-0000-4000-8000-000000000001',
    slug: 'triples-seguidos',
    title: 'Triples seguidos',
    short_description: '¿Cuántos triples encadenas sin fallar?',
    discipline: 'basketball',
    difficulty: 'hard',
    league_eligible: true,
    max_attempts: 2,
    entry_cost_coins: 150,
    reward_diamonds: { min: 50, max: 200 },
    metric: { kind: 'count', better: 'higher', unit_label: 'triples', time_limit_seconds: null },
    image_url: 'https://media.test/challenges/triples-seguidos.jpg',
    ...overrides,
  };
}

export const triples = challengeSummary();

export const juggling = challengeSummary({
  id: '00000000-0000-4000-8000-000000000002',
  slug: 'dominio-de-balon',
  title: 'Dominio de balón',
  short_description: '¿Cuántos toques seguidos puedes dar sin que caiga?',
  discipline: 'football',
  difficulty: 'medium',
  max_attempts: 1,
  entry_cost_coins: 100,
  image_url: 'https://media.test/challenges/dominio-de-balon.jpg',
});

export const sprint = challengeSummary({
  id: '00000000-0000-4000-8000-000000000003',
  slug: '100-metros',
  title: '100 metros',
  short_description: 'Tu mejor tiempo en 100 metros lisos.',
  discipline: 'athletics',
  difficulty: 'medium',
  league_eligible: false,
  max_attempts: 1,
  metric: { kind: 'time', better: 'lower', unit_label: 'segundos', time_limit_seconds: null },
  image_url: 'https://media.test/challenges/100-metros.jpg',
});

export function challengeDetail(overrides: Partial<ChallengeDetail> = {}): ChallengeDetail {
  return {
    ...triples,
    format: 'Lanza triples uno tras otro.',
    scoring: 'Cuenta cada canasta desde detrás de la línea.',
    attempt_end: 'Termina con el primer fallo.',
    rules: ['Canasta a 3,05 m.'],
    validation: 'Graba en un solo plano.',
    technique: 'Repite tu mecánica.',
    warm_up: ['Movilidad de hombros.'],
    safety: ['Pista seca.'],
    ...overrides,
  };
}
