import { useRecordings } from './recordings';

afterEach(() => useRecordings.setState({ byAttempt: {} }));

it('guarda la grabación de un intento hasta que se envía o se abandona', () => {
  useRecordings.getState().save('a1', { uri: 'file:///a.mov', durationMs: 31_000 });
  useRecordings.getState().save('a2', { uri: 'file:///b.mov', durationMs: 12_000 });

  expect(useRecordings.getState().byAttempt.a1).toEqual({
    uri: 'file:///a.mov',
    durationMs: 31_000,
  });

  useRecordings.getState().clear('a1');

  expect(useRecordings.getState().byAttempt.a1).toBeUndefined();
  expect(useRecordings.getState().byAttempt.a2).toBeDefined();
});
