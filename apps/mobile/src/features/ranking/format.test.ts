import { NBSP } from '@/shared/util/format';

import { entry, season } from './__fixtures__/rankings';
import {
  entryAccessibilityLabel,
  ordinal,
  pointsGainLabel,
  pointsLabel,
  seasonName,
  seasonStatusLabel,
  standingLabel,
  streakLabel,
  weekLabel,
} from './format';

describe('seasonName', () => {
  it.each([
    ['2026-12', 'Diciembre de 2026'],
    ['2027-01', 'Enero de 2027'],
    ['raro', 'raro'],
  ])('%s → %s', (id, name) => {
    expect(seasonName(id)).toBe(name);
  });
});

describe('seasonStatusLabel', () => {
  it('días restantes', () => {
    expect(seasonStatusLabel(season(), new Date('2026-12-20T12:00:00Z'))).toBe(
      `Quedan 12${NBSP}días`,
    );
  });

  it('último día', () => {
    expect(seasonStatusLabel(season(), new Date('2026-12-31T10:00:00Z'))).toBe(
      'Último día de temporada',
    );
  });

  it('día de margen', () => {
    expect(seasonStatusLabel(season({ status: 'validating' }), new Date())).toBe(
      'Día de margen: se validan los últimos intentos',
    );
  });

  it('cerrada (o un estado nuevo de la API)', () => {
    expect(seasonStatusLabel(season({ status: 'closed' }), new Date())).toBe('Temporada cerrada');
  });
});

it('puntos con separador de miles', () => {
  expect(pointsLabel(1240)).toBe(`1.240${NBSP}pts`);
});

it('lectura completa de una fila', () => {
  expect(entryAccessibilityLabel(entry({ rank: 12, points: 1240 }))).toBe(
    `Posición 12, Ana Pérez, 1.240${NBSP}puntos`,
  );
  expect(entryAccessibilityLabel(entry({ is_me: true, points: 1 }))).toBe(
    `Posición 1, Tú, 1${NBSP}punto`,
  );
});

describe('puesto en un reto (ADR 0011)', () => {
  it('ordinal y «N.º de M»; solo el ordinal si va solo', () => {
    expect(ordinal(2)).toBe('2.º');
    expect(standingLabel(2, 5)).toBe('2.º de 5');
    expect(standingLabel(1, 1)).toBe('1.º');
    expect(standingLabel(3, 1240)).toBe('3.º de 1.240');
  });

  it('puntos que aporta una participación', () => {
    expect(pointsGainLabel(110)).toBe(`+110${NBSP}pts`);
  });
});

describe('weekLabel', () => {
  it('la semana en curso es «Esta semana»', () => {
    expect(weekLabel('2026-11-30', true)).toBe('Esta semana');
  });

  it('las demás, por su lunes, sin que la zona horaria mueva el día', () => {
    expect(weekLabel('2026-11-30')).toBe('Semana del 30 de noviembre');
    expect(weekLabel('2027-01-04')).toBe('Semana del 4 de enero');
  });

  it('una fecha ilegible no rompe: se muestra tal cual', () => {
    expect(weekLabel('x')).toBe('Semana del x');
  });
});

describe('streakLabel', () => {
  it('semanas o «Sin racha»', () => {
    expect(streakLabel(0)).toBe('Sin racha');
    expect(streakLabel(1)).toBe(`1${NBSP}semana`);
    expect(streakLabel(4)).toBe(`4${NBSP}semanas`);
  });
});
