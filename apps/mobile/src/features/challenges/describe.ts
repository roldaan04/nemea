import { formatNumber, pluralize } from '@/shared/util/format';

import type { ChallengeSummary } from './types';

const MODE_LABEL = { league: 'Reto de Liga', free: 'Reto Libre' } as const;

/**
 * Frase completa para lectores de pantalla: las tarjetas se anuncian como un único botón con
 * toda su información (nemea-design §10: anunciar cifras completas).
 */
export function describeChallenge(
  challenge: Pick<ChallengeSummary, 'title' | 'mode' | 'maxAttempts' | 'costCoins'>,
): string {
  const attempts = pluralize(challenge.maxAttempts, 'intento', 'intentos');
  const cost = `coste ${formatNumber(challenge.costCoins)} monedas`;
  return `${challenge.title}. ${MODE_LABEL[challenge.mode]}, ${attempts}, ${cost}.`;
}
