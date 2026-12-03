import { formatNumber, NBSP, pluralize } from '@/shared/util/format';

import type { RankingEntry, Season } from './types';

const DAY_MS = 24 * 60 * 60 * 1000;

/** «Diciembre de 2026» a partir del id «2026-12» (sin depender de Intl). */
export function seasonName(seasonId: string): string {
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
