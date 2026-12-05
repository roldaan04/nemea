import { formatResult, parseReviewValue, reviewInputValue } from './format';

const NBSP = ' ';

describe('formato de resultados', () => {
  it('formatea tiempos en segundos y conteos con unidad', () => {
    expect(formatResult(11950, 'time', null)).toBe(`11,95${NBSP}s`);
    expect(formatResult(12345, 'count', 'toques')).toBe(`12.345${NBSP}toques`);
  });

  it('el valor del revisor va en la unidad que ve', () => {
    expect(parseReviewValue('11,95', 'time')).toBe(11950);
    expect(parseReviewValue('12', 'count')).toBe(12);
    expect(parseReviewValue('12.5', 'count')).toBeNull();
    expect(parseReviewValue('-3', 'count')).toBeNull();
    expect(parseReviewValue('', 'count')).toBeNull();
    expect(reviewInputValue(11950, 'time')).toBe('11,95');
  });
});
