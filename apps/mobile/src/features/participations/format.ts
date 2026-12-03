import { formatWeekday } from '@/shared/util/date';
import { formatNumber, NBSP } from '@/shared/util/format';

import type { Attempt, Participation } from './types';

/**
 * Resultado legible: «30 triples» (repeticiones) o «11,95 s» (tiempo en milisegundos).
 * Un `metric_kind` desconocido (valor nuevo de la API) se muestra como número sin unidad.
 */
export function formatResult(
  value: number,
  metricKind: string,
  unitLabel: string | null | undefined,
): string {
  if (metricKind === 'time') {
    // Sin Intl: separador decimal español fijo, igual en Hermes y en Jest.
    return `${(value / 1000).toFixed(2).replace('.', ',')}${NBSP}s`;
  }
  const amount = formatNumber(value);
  return metricKind === 'count' && unitLabel ? `${amount}${NBSP}${unitLabel}` : amount;
}

const STATE_LABELS: Readonly<Record<string, string>> = {
  active: 'En marcha',
  completed: 'Terminado',
  expired: 'Semana cerrada',
};

/** Estado de la participación para la UI; uno nuevo de la API usa una etiqueta genérica. */
export const participationStateLabel = (state: string): string =>
  Object.hasOwn(STATE_LABELS, state) ? (STATE_LABELS[state] ?? 'Otro estado') : 'Otro estado';

const ATTEMPT_LABELS: Readonly<Record<string, string>> = {
  in_progress: 'En curso',
  submitted: 'Registrado',
  abandoned: 'Abandonado',
};

export const attemptStatusLabel = (status: string): string =>
  Object.hasOwn(ATTEMPT_LABELS, status) ? (ATTEMPT_LABELS[status] ?? 'Otro estado') : 'Otro estado';

/** «Intentos 1/2». */
export const attemptsUsedLabel = (participation: Participation): string =>
  `${participation.attempts_used}/${participation.max_attempts}`;

/**
 * Situación de un intento para el usuario, incluida la validación (Fase 4):
 * «Pendiente de validar · 30 triples», «Validado · 28 triples», «Rechazado: motivo».
 */
export function attemptOutcomeLabel(
  attempt: Attempt,
  metricKind: string,
  unitLabel: string | null | undefined,
): string {
  if (attempt.status !== 'submitted') return attemptStatusLabel(attempt.status);
  const declared =
    attempt.result_value === null ? '' : formatResult(attempt.result_value, metricKind, unitLabel);
  switch (attempt.validation_status) {
    case 'validated': {
      const value = attempt.validated_value ?? attempt.result_value;
      return `Validado · ${value === null ? '' : formatResult(value, metricKind, unitLabel)}`;
    }
    case 'rejected':
      return `Rechazado: ${attempt.rejection_reason ?? 'sin motivo'}`;
    case 'pending':
      return `Pendiente de validar · ${declared}`;
    default:
      return `Registrado · ${declared}`;
  }
}

/**
 * Situación de una participación de Liga en su grupo (mismo reto y semana, decisión #4).
 * Los puntos se recalculan con cada validación del grupo hasta que se congela la temporada.
 */
export function leagueStandingLabel(
  participation: Pick<Participation, 'league_points' | 'league_rank' | 'league_field_size'>,
): string {
  const { league_points: points, league_rank: rank, league_field_size: field } = participation;
  if (points == null || rank == null || field == null) {
    return 'Sumarás puntos de ranking cuando te validen un intento.';
  }
  if (field === 1) {
    return 'Vas 1.º en este reto esta semana. Si otros te superan, tus puntos bajarán.';
  }
  return `Vas ${formatNumber(rank)}.º de ${formatNumber(field)} en este reto esta semana. Tus puntos pueden cambiar hasta que cierre la temporada.`;
}

/**
 * Cuándo llegan las recompensas que dependen de la clasificación final de la semana (R15): los
 * diamantes y, en Liga, la XP por puesto. `null` si ya se repartieron o aún no hay nada validado.
 */
export function rewardsPendingLabel(
  participation: Pick<
    Participation,
    'mode' | 'best_result' | 'rewards_settled' | 'rewards_settle_at'
  >,
): string | null {
  const { best_result: best, rewards_settled: settled, rewards_settle_at: at } = participation;
  if (settled || best === null || at == null) return null;
  const what =
    participation.mode === 'league' ? 'Los diamantes y la XP por puesto' : 'Los diamantes';
  return `${what} se reparten al cerrar la semana, el ${formatWeekday(at)}, con la clasificación final.`;
}
