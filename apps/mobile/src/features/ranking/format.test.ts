import { NBSP } from '@/shared/util/format';

import { entry, season } from './__fixtures__/rankings';
import { entryAccessibilityLabel, pointsLabel, seasonName, seasonStatusLabel } from './format';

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
