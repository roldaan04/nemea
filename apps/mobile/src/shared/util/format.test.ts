import { formatNumber, NBSP, pluralize } from './format';

describe('formatNumber', () => {
  it.each([
    [0, '0'],
    [7, '7'],
    [320, '320'],
    [1240, '1.240'],
    [12500, '12.500'],
    [1234567, '1.234.567'],
    [-1880, '-1.880'],
  ])('%d → %s', (value, expected) => {
    expect(formatNumber(value)).toBe(expected);
  });

  it('trunca decimales (las cifras de juego son enteras)', () => {
    expect(formatNumber(1240.9)).toBe('1.240');
  });

  it.each([NaN, Infinity])('rechaza %p', (value) => {
    expect(() => formatNumber(value)).toThrow(RangeError);
  });
});

describe('pluralize', () => {
  it('usa singular solo para 1 y une con espacio de no separación', () => {
    expect(pluralize(1, 'intento', 'intentos')).toBe(`1${NBSP}intento`);
    expect(pluralize(2, 'intento', 'intentos')).toBe(`2${NBSP}intentos`);
    expect(pluralize(0, 'intento', 'intentos')).toBe(`0${NBSP}intentos`);
  });
});
