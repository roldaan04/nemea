import { MAX_RECORDING_SECONDS, parseResult, recordingLimitSeconds } from './policy';

describe('parseResult', () => {
  it.each([
    ['30', 'count', 30],
    [' 0 ', 'count', 0],
    ['100000', 'count', 100_000],
    ['12,34', 'time', 12_340],
    ['12.3', 'time', 12_300],
    ['9', 'time', 9_000],
  ])('«%s» (%s) → %d', (input, kind, expected) => {
    expect(parseResult(input, kind)).toEqual({ ok: true, value: expected });
  });

  it.each([
    ['', 'count'],
    ['12,5', 'count'],
    ['-3', 'count'],
    ['100001', 'count'],
    ['abc', 'time'],
    ['0', 'time'],
    ['3601', 'time'],
    ['1,2345', 'time'],
  ])('«%s» (%s) no es válido', (input, kind) => {
    expect(parseResult(input, kind).ok).toBe(false);
  });
});

describe('recordingLimitSeconds', () => {
  it('sin tiempo fijo, el máximo general', () => {
    expect(recordingLimitSeconds(null)).toBe(MAX_RECORDING_SECONDS);
  });

  it('con tiempo fijo, ese tiempo más margen', () => {
    expect(recordingLimitSeconds(60)).toBe(70);
  });

  it('nunca supera el máximo general', () => {
    expect(recordingLimitSeconds(900)).toBe(MAX_RECORDING_SECONDS);
  });
});
