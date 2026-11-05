import { difficultyLabel, disciplineLabel, durationLabel } from './labels';

describe('etiquetas del catálogo', () => {
  it.each([
    ['basketball', 'Baloncesto'],
    ['football', 'Fútbol'],
    ['athletics', 'Atletismo'],
    ['strength', 'Fuerza'],
  ])('disciplina %s → %s', (code, label) => {
    expect(disciplineLabel(code)).toBe(label);
  });

  it.each(['swimming', 'constructor', '__proto__', 'toString', ''])(
    'una disciplina desconocida (%p) usa la etiqueta genérica',
    (code) => {
      expect(disciplineLabel(code)).toBe('Otros');
    },
  );

  it.each([
    ['easy', 'Fácil'],
    ['medium', 'Media'],
    ['hard', 'Difícil'],
    ['extreme', 'Sin clasificar'],
    ['hasOwnProperty', 'Sin clasificar'],
  ])('dificultad %s → %s', (code, label) => {
    expect(difficultyLabel(code)).toBe(label);
  });

  it.each([
    [1, '1 segundo'],
    [45, '45 segundos'],
    [60, '1 minuto'],
    [120, '2 minutos'],
    [90, '1 min 30 s'],
  ])('duración %d s → %s', (seconds, label) => {
    expect(durationLabel(seconds)).toBe(label);
  });
});
