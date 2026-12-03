import { formatResult } from '@/features/participations/format';
import { formatNumber, pluralize } from '@/shared/util/format';

import type { Celebration, Movement } from './types';

const REASON_LABELS: Readonly<Record<string, string>> = {
  welcome: 'Bienvenida',
  weekly_activity: 'Actividad semanal',
  league_weekly_bonus: 'Bonus de Liga semanal',
  league_entry: 'Entrada de Liga',
  free_entry: 'Entrada Libre',
  participation_xp: 'Reto validado',
  league_position_xp: 'Puesto en tu grupo de Liga',
  league_diamonds: 'Rendimiento en Liga',
  free_diamonds: 'Rendimiento en Libre',
  achievement: 'Logro desbloqueado',
  season_end_xp: 'Cierre de temporada',
};

/** Motivo de un movimiento en claro; uno nuevo de la API se muestra genérico. */
export const movementReasonLabel = (reason: string): string =>
  Object.hasOwn(REASON_LABELS, reason) ? (REASON_LABELS[reason] ?? 'Movimiento') : 'Movimiento';

export type AssetKind = 'coins' | 'leagueBonus' | 'diamonds' | 'xp' | 'other';

export function assetKind(asset: string): AssetKind {
  switch (asset) {
    case 'coins':
      return 'coins';
    case 'coins_league_bonus':
      return 'leagueBonus';
    case 'diamonds':
      return 'diamonds';
    case 'xp':
      return 'xp';
    default:
      return 'other';
  }
}

const ASSET_UNITS: Readonly<Record<AssetKind, [string, string]>> = {
  coins: ['moneda', 'monedas'],
  leagueBonus: ['moneda de bonus', 'monedas de bonus'],
  diamonds: ['diamante', 'diamantes'],
  xp: ['XP', 'XP'],
  other: ['unidad', 'unidades'],
};

/** «+50 monedas», «−150 monedas de bonus», «+25 XP». */
export function movementAmountLabel(movement: Pick<Movement, 'asset' | 'delta'>): string {
  const [singular, plural] = ASSET_UNITS[assetKind(movement.asset)];
  const sign = movement.delta > 0 ? '+' : '−';
  return `${sign}${pluralize(Math.abs(movement.delta), singular, plural)}`;
}

export type CelebrationContent = {
  kind: 'record' | 'achievement' | 'level_up' | 'season_end' | 'other';
  title: string;
  body: string;
};

const asNumber = (value: unknown): number | null =>
  typeof value === 'number' && Number.isFinite(value) ? value : null;
const asText = (value: unknown): string | null => (typeof value === 'string' ? value : null);

/**
 * Texto de una celebración a partir de su `payload` (JSON libre de la API). Se valida campo a
 * campo: un payload incompleto o un `kind` nuevo dan un mensaje genérico, nunca un fallo.
 */
export function celebrationContent(celebration: Celebration): CelebrationContent {
  const payload = celebration.payload;
  switch (celebration.kind) {
    case 'record': {
      const value = asNumber(payload.value);
      const title = asText(payload.challenge_title) ?? 'tu reto';
      const metric = asText(payload.metric_kind) ?? 'count';
      const result = value === null ? '' : `: ${formatResult(value, metric, null)}`;
      return {
        kind: 'record',
        title: 'Nuevo récord',
        body: `En ${title}${result}. Ahora a por el siguiente.`,
      };
    }
    case 'achievement': {
      const rewards = [
        asNumber(payload.reward_xp)
          ? `+${formatNumber(asNumber(payload.reward_xp) ?? 0)} XP`
          : null,
        asNumber(payload.reward_diamonds)
          ? `+${pluralize(asNumber(payload.reward_diamonds) ?? 0, 'diamante', 'diamantes')}`
          : null,
      ].filter((item): item is string => item !== null);
      return {
        kind: 'achievement',
        title: asText(payload.title) ?? 'Logro desbloqueado',
        body:
          rewards.length > 0
            ? `Logro desbloqueado: ${rewards.join(' y ')}.`
            : 'Logro desbloqueado.',
      };
    }
    case 'level_up': {
      const level = asNumber(payload.level);
      return {
        kind: 'level_up',
        title: level === null ? 'Subes de nivel' : `Nivel ${formatNumber(level)}`,
        body: 'Sigue sumando XP con cada reto validado.',
      };
    }
    case 'season_end': {
      const rank = asNumber(payload.rank);
      const players = asNumber(payload.players);
      const xp = asNumber(payload.xp);
      const place =
        rank === null
          ? 'Temporada cerrada.'
          : `Terminas ${formatNumber(rank)}.º${players ? ` de ${formatNumber(players)}` : ''}.`;
      return {
        kind: 'season_end',
        title: 'Fin de temporada',
        body: xp ? `${place} Ganas ${formatNumber(xp)} XP.` : place,
      };
    }
    default:
      return { kind: 'other', title: '¡Bien hecho!', body: 'Tienes algo nuevo en tu perfil.' };
  }
}
