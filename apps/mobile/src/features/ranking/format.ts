import { formatNumber, NBSP, pluralize } from '@/shared/util/format';

import type { RankingEntry, Season } from './types';

const DAY_MS = 24 * 60 * 60 * 1000;

const MONTHS = [
  'Enero',
  'Febrero',
  'Marzo',
  'Abril',
  'Mayo',
  'Junio',
  'Julio',
  'Agosto',
  'Septiembre',
  'Octubre',
  'Noviembre',
  'Diciembre',
];

/** «Diciembre de 2026» a partir del id «2026-12» (sin depender de Intl). */
export function seasonName(seasonId: string): string {
  const [year, month] = seasonId.split('-');
  const name = MONTHS[Number(month) - 1];
  return name && year ? `${name} de ${year}` : seasonId;
}

/** Estado de la temporada en una línea: días restantes, día de margen o cerrada. */
export function seasonStatusLabel(season: Season, now: Date): string {
  if (season.status === 'open') {
    const left = Math.ceil((new Date(season.ends_at).getTime() - now.getTime()) / DAY_MS);
    if (left <= 1) return 'Último día de temporada';
    return `Quedan ${pluralize(left, 'día', 'días')}`;
  }
  if (season.status === 'validating') return 'Día de margen: se validan los últimos intentos';
  return 'Temporada cerrada';
}

export function pointsLabel(points: number): string {
  return `${formatNumber(points)}${NBSP}pts`;
}

/** Etiqueta completa para lectores de pantalla («Posición 12, 1.240 puntos»). */
export function entryAccessibilityLabel(entry: RankingEntry): string {
  const who = entry.is_me ? 'Tú' : entry.display_name;
  return `Posición ${formatNumber(entry.rank)}, ${who}, ${pluralize(entry.points, 'punto', 'puntos')}`;
}

/** «2.º» (puesto de competición). */
export const ordinal = (rank: number): string => `${formatNumber(rank)}.º`;

/** «2.º de 5» en un reto y semana; «1.º» si va solo. */
export function standingLabel(rank: number, fieldSize: number): string {
  return fieldSize <= 1 ? ordinal(rank) : `${ordinal(rank)} de ${formatNumber(fieldSize)}`;
}

/** «+110 pts»: lo que aporta una participación al total. */
export const pointsGainLabel = (points: number): string => `+${pointsLabel(points)}`;

/**
 * «Esta semana» o «Semana del 30 de noviembre» para el lunes «AAAA-MM-DD». Se lee la fecha tal
 * cual (sin `Date`), para que la zona del móvil no la mueva un día.
 */
export function weekLabel(weekStart: string, isCurrent = false): string {
  if (isCurrent) return 'Esta semana';
  const [, month, day] = weekStart.split('-').map(Number);
  const name = month ? MONTHS[month - 1]?.toLowerCase() : undefined;
  return day && name ? `Semana del ${day} de ${name}` : `Semana del ${weekStart}`;
}

/** «3 semanas» de racha de Liga; «Sin racha» si está a cero. */
export function streakLabel(weeks: number): string {
  return weeks > 0 ? pluralize(weeks, 'semana', 'semanas') : 'Sin racha';
}
