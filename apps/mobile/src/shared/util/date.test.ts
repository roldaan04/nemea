import { formatTimeAgo } from './date';

const NOW = new Date('2026-12-20T12:00:00Z');
const ago = (ms: number) => new Date(NOW.getTime() - ms).toISOString();
const MIN = 60_000;
const HOUR = 60 * MIN;
const DAY = 24 * HOUR;

describe('formatTimeAgo', () => {
  it.each([
    [0, 'ahora'],
    [59_000, 'ahora'],
    [MIN, 'hace 1 min'],
    [59 * MIN, 'hace 59 min'],
    [HOUR, 'hace 1 h'],
    [23 * HOUR, 'hace 23 h'],
    [DAY, 'hace 1 día'],
    [6 * DAY, 'hace 6 días'],
  ])('%i ms → %s', (elapsed, expected) => {
    expect(formatTimeAgo(ago(elapsed), NOW)).toBe(expected);
  });

  it('a partir de una semana muestra la fecha', () => {
    expect(formatTimeAgo('2026-12-05T12:00:00Z', NOW)).toBe('5 de diciembre');
  });

  it('una fecha futura (reloj desfasado) cuenta como «ahora»', () => {
    expect(formatTimeAgo(ago(-5 * MIN), NOW)).toBe('ahora');
  });

  it('rechaza una fecha inválida', () => {
    expect(() => formatTimeAgo('no-es-fecha', NOW)).toThrow(RangeError);
  });
});
