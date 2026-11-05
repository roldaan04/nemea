import { describeChallenge } from '@/features/challenges/describe';
import { slotOrdinal } from '@/features/league/components/LeagueSlotCard';
import { initialsOf } from '@/shared/components/Avatar';
import { NBSP } from '@/shared/util/format';
import { formatDayMonth, formatWeekday } from '@/shared/util/date';

describe('describeChallenge', () => {
  const challenge = { title: '100 metros', max_attempts: 1, entry_cost_coins: 1500 };

  it('resume título, modalidad, intentos y coste en una frase', () => {
    expect(describeChallenge({ ...challenge, league_eligible: true })).toBe(
      `100 metros. Reto de Liga, 1${NBSP}intento, coste 1.500 monedas.`,
    );
  });

  it('un reto no elegible para Liga se anuncia como solo libre', () => {
    expect(describeChallenge({ ...challenge, league_eligible: false })).toBe(
      `100 metros. Reto solo libre, 1${NBSP}intento, coste 1.500 monedas.`,
    );
  });
});

describe('slotOrdinal', () => {
  it.each([
    [0, 'primer'],
    [1, 'segundo'],
    [2, 'tercer'],
    [3, '4.º'],
  ])('%d → %s', (index, expected) => {
    expect(slotOrdinal(index)).toBe(expected);
  });
});

describe('initialsOf', () => {
  it.each([
    ['David', 'D'],
    ['David Roldán', 'DR'],
    ['  maría  josé  pérez ', 'MP'],
  ])('%p → %s', (name, expected) => {
    expect(initialsOf(name)).toBe(expected);
  });
});

describe('formatWeekday', () => {
  it('devuelve el día en español en la zona indicada', () => {
    expect(formatWeekday('2026-11-09T00:00:00+01:00', 'Europe/Madrid')).toBe('lunes');
    expect(formatWeekday('2026-11-09T00:00:00+01:00', 'UTC')).toBe('domingo');
  });

  it('rechaza fechas inválidas', () => {
    expect(() => formatWeekday('no-es-fecha')).toThrow(RangeError);
  });
});

describe('formatDayMonth', () => {
  it('devuelve día y mes en español', () => {
    expect(formatDayMonth('2026-12-05T10:00:00Z')).toBe('5 de diciembre');
  });

  it('rechaza fechas inválidas', () => {
    expect(() => formatDayMonth('nope')).toThrow(RangeError);
  });
});
