import { NBSP } from '@/shared/util/format';

import { attempt, participation } from './__fixtures__/participations';
import {
  attemptOutcomeLabel,
  attemptStatusLabel,
  attemptsUsedLabel,
  formatResult,
  leagueStandingLabel,
  participationStateLabel,
} from './format';

describe('formatResult', () => {
  it.each([
    [30, 'count', 'triples', `30${NBSP}triples`],
    [1240, 'count', 'toques', `1.240${NBSP}toques`],
    [0, 'count', 'flexiones', `0${NBSP}flexiones`],
    [11950, 'time', 'segundos', `11,95${NBSP}s`],
    [60000, 'time', null, `60,00${NBSP}s`],
    [42, 'distance', 'metros', '42'],
  ])('%d (%s, %s) → %s', (value, kind, unit, expected) => {
    expect(formatResult(value, kind, unit)).toBe(expected);
  });
});

describe('etiquetas de estado', () => {
  it.each([
    ['active', 'En marcha'],
    ['completed', 'Terminado'],
    ['expired', 'Semana cerrada'],
    ['pending_validation', 'Otro estado'],
    ['constructor', 'Otro estado'],
  ])('participación %s → %s', (state, label) => {
    expect(participationStateLabel(state)).toBe(label);
  });

  it.each([
    ['in_progress', 'En curso'],
    ['submitted', 'Registrado'],
    ['abandoned', 'Abandonado'],
    ['validated', 'Otro estado'],
  ])('intento %s → %s', (status, label) => {
    expect(attemptStatusLabel(status)).toBe(label);
  });

  it('intentos usados sobre el total', () => {
    expect(attemptsUsedLabel(participation({ attempts_used: 1, max_attempts: 2 }))).toBe('1/2');
  });
});

describe('attemptOutcomeLabel', () => {
  it.each([
    [attempt({ validation_status: 'pending' }), `Pendiente de validar · 30${NBSP}triples`],
    [
      attempt({ validation_status: 'validated', validated_value: 28, reviewed_at: 'x' }),
      `Validado · 28${NBSP}triples`,
    ],
    [
      attempt({ validation_status: 'rejected', rejection_reason: 'No se ven tus pies.' }),
      'Rechazado: No se ven tus pies.',
    ],
    [attempt({ status: 'abandoned', result_value: null, validation_status: null }), 'Abandonado'],
    [attempt({ status: 'in_progress', result_value: null, validation_status: null }), 'En curso'],
  ])('%#', (value, label) => {
    expect(attemptOutcomeLabel(value, 'count', 'triples')).toBe(label);
  });
});

describe('leagueStandingLabel', () => {
  it('sin puntos todavía', () => {
    expect(leagueStandingLabel(participation())).toBe(
      'Sumarás puntos de ranking cuando te validen un intento.',
    );
  });

  it('solo en el grupo', () => {
    expect(
      leagueStandingLabel(
        participation({ league_points: 120, league_rank: 1, league_field_size: 1 }),
      ),
    ).toBe('Vas 1.º en este reto esta semana. Si otros te superan, tus puntos bajarán.');
  });

  it('con más participantes', () => {
    expect(
      leagueStandingLabel(
        participation({ league_points: 110, league_rank: 2, league_field_size: 5 }),
      ),
    ).toBe(
      'Vas 2.º de 5 en este reto esta semana. Tus puntos pueden cambiar hasta que cierre la temporada.',
    );
  });
});
