import { formatNumber, pluralize } from '@/shared/util/format';

import type { ChallengeSummary } from './types';

/** Modalidad del reto para lectores de pantalla (decisión #22: elegible para Liga o solo libre). */
export function challengeModeLabel(leagueEligible: boolean): string {
  return leagueEligible ? 'Reto de Liga' : 'Reto solo libre';
}

/**
 * Frase completa para lectores de pantalla: las tarjetas se anuncian como un único botón con
 * toda su información (nemea-design §10: anunciar cifras completas).
 */
export function describeChallenge(
  challenge: Pick<
    ChallengeSummary,
    'title' | 'league_eligible' | 'max_attempts' | 'entry_cost_coins'
  >,
): string {
  const attempts = pluralize(challenge.max_attempts, 'intento', 'intentos');
  const cost = `coste ${formatNumber(challenge.entry_cost_coins)} monedas`;
  return `${challenge.title}. ${challengeModeLabel(challenge.league_eligible)}, ${attempts}, ${cost}.`;
}
