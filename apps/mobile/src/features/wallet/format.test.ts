import { NBSP } from '@/shared/util/format';

import { celebration, movement } from './__fixtures__/wallet';
import { celebrationContent, movementAmountLabel, movementReasonLabel } from './format';

describe('movimientos', () => {
  it('traduce motivos conocidos y tolera los nuevos', () => {
    expect(movementReasonLabel('league_entry')).toBe('Entrada de Liga');
    expect(movementReasonLabel('season_end_xp')).toBe('Cierre de temporada');
    expect(movementReasonLabel('toString')).toBe('Movimiento');
    expect(movementReasonLabel('algo_nuevo')).toBe('Movimiento');
  });

  it('cantidad con signo y unidad del activo', () => {
    expect(movementAmountLabel(movement({ asset: 'coins', delta: 1500 }))).toBe(
      `+1.500${NBSP}monedas`,
    );
    expect(movementAmountLabel(movement({ asset: 'coins_league_bonus', delta: -150 }))).toBe(
      `−150${NBSP}monedas de bonus`,
    );
    expect(movementAmountLabel(movement({ asset: 'diamonds', delta: 1 }))).toBe(
      `+1${NBSP}diamante`,
    );
    expect(movementAmountLabel(movement({ asset: 'xp', delta: 25 }))).toBe(`+25${NBSP}XP`);
  });
});

describe('celebraciones', () => {
  it('récord con resultado de tiempo', () => {
    const content = celebrationContent(
      celebration({
        kind: 'record',
        payload: { challenge_title: '100 m', metric_kind: 'time', value: 13_500, previous: 14_000 },
      }),
    );
    expect(content.title).toBe('Nuevo récord');
    expect(content.body).toBe(`En 100 m: 13,50${NBSP}s. Ahora a por el siguiente.`);
  });

  it('logro: solo XP, aunque un payload antiguo traiga diamantes', () => {
    const content = celebrationContent(
      celebration({
        kind: 'achievement',
        payload: { title: 'Primer podio', reward_xp: 100, reward_diamonds: 25 },
      }),
    );
    expect(content).toEqual({
      kind: 'achievement',
      title: 'Primer podio',
      body: 'Logro desbloqueado: +100 XP.',
    });
  });

  it('subida de varios niveles: un solo aviso con el salto entero y la XP ganada', () => {
    const content = celebrationContent(celebration());
    expect(content.title).toBe('Nivel 3');
    expect(content.body).toBe(
      'Del nivel 1 al 3 con +300 XP. Sigue sumando XP con cada reto validado.',
    );
    expect(content.levelJump).toEqual({ fromLevel: 1, toLevel: 3, xpGained: 300 });
  });

  it('subida de nivel antigua sin from_level: se asume un nivel', () => {
    const content = celebrationContent(celebration({ payload: { level: 4 } }));
    expect(content.body).toBe('Subes al nivel 4. Sigue sumando XP con cada reto validado.');
    expect(content.levelJump).toEqual({ fromLevel: 3, toLevel: 4, xpGained: null });
  });

  it('fin de temporada con puesto y XP', () => {
    const content = celebrationContent(
      celebration({ kind: 'season_end', payload: { rank: 2, players: 40, xp: 500 } }),
    );
    expect(content.body).toBe('Terminas 2.º de 40. Ganas 500 XP.');
  });

  it('payload incompleto o tipo nuevo: mensaje genérico, sin fallar', () => {
    expect(celebrationContent(celebration({ kind: 'level_up', payload: {} })).title).toBe(
      'Subes de nivel',
    );
    expect(celebrationContent(celebration({ kind: 'record', payload: { value: 'x' } })).body).toBe(
      'En tu reto. Ahora a por el siguiente.',
    );
    expect(celebrationContent(celebration({ kind: 'nuevo', payload: {} })).kind).toBe('other');
  });
});
