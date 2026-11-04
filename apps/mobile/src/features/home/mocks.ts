import type { ChallengeSummary } from '@/features/challenges/types';

import type { HomeSummary } from './types';

/**
 * Datos de demostración de la Fase 0 (cifras ilustrativas del moodboard, no reglas de negocio).
 * Se eliminan cuando Inicio consuma la API (Fases 2–3).
 */
const challenges = {
  triples: {
    id: 'triples-seguidos',
    title: '10 triples seguidos',
    description: 'Encesta 10 triples consecutivos sin fallar.',
    mode: 'league',
    maxAttempts: 2,
    costCoins: 150,
    rewardDiamonds: { min: 50, max: 200 },
    image: require('../../../assets/demo/challenges/triples-seguidos.jpg'),
  },
  juggling: {
    id: 'dominio-de-balon',
    title: 'Dominio de balón',
    description: '¿Cuántos toques seguidos puedes hacer sin que caiga?',
    mode: 'free',
    maxAttempts: 1,
    costCoins: 100,
    rewardDiamonds: { min: 20, max: 80 },
    image: require('../../../assets/demo/challenges/dominio-de-balon.jpg'),
  },
  sprint: {
    id: '100-metros',
    title: '100 metros',
    description: 'Tu mejor tiempo en 100 metros lisos.',
    mode: 'league',
    maxAttempts: 1,
    costCoins: 150,
    rewardDiamonds: { min: 40, max: 160 },
    image: require('../../../assets/demo/challenges/100-metros.jpg'),
  },
  pushUps: {
    id: 'flexiones-1-minuto',
    title: 'Flexiones 1 minuto',
    description: 'Máximo número de flexiones en 1 minuto.',
    mode: 'league',
    maxAttempts: 2,
    costCoins: 150,
    rewardDiamonds: { min: 30, max: 120 },
    image: require('../../../assets/demo/challenges/flexiones-1-minuto.jpg'),
  },
} satisfies Record<string, ChallengeSummary>;

export const homeMock: HomeSummary = {
  user: { firstName: 'David', level: 12 },
  wallet: { coins: 320, diamonds: 48 },
  isFirstTime: false,
  featured: [challenges.triples, challenges.juggling, challenges.sprint],
  league: {
    slots: [
      { kind: 'used', challenge: challenges.triples },
      { kind: 'used', challenge: challenges.pushUps },
      { kind: 'free' },
    ],
    resetsAt: '2026-11-09T00:00:00+01:00',
  },
  recommended: [challenges.juggling, challenges.sprint],
};

/** Variante «primera vez»: sin retos jugados y los huecos de Liga libres. */
export const homeMockFirstTime: HomeSummary = {
  ...homeMock,
  isFirstTime: true,
  wallet: { coins: 450, diamonds: 0 },
  league: { ...homeMock.league, slots: [{ kind: 'free' }, { kind: 'free' }, { kind: 'free' }] },
};
