import { act, renderHook, waitFor } from '@testing-library/react-native';

import { homeMock } from './mocks';
import { mockHomeSource, useHomeData, type HomeSource } from './useHomeData';

describe('useHomeData', () => {
  it('empieza cargando y pasa a éxito con los datos de la fuente', async () => {
    const source: HomeSource = jest.fn(() => Promise.resolve(homeMock));

    const { result } = await renderHook(() => useHomeData(source));

    await waitFor(() =>
      expect(result.current.state).toEqual({ status: 'success', data: homeMock }),
    );
  });

  it('pasa a error si la fuente falla y reintenta al llamar a retry', async () => {
    const source = jest
      .fn<Promise<typeof homeMock>, []>()
      .mockRejectedValueOnce(new Error('network'))
      .mockResolvedValueOnce(homeMock);

    const { result } = await renderHook(() => useHomeData(source));
    await waitFor(() => expect(result.current.state.status).toBe('error'));

    await act(async () => result.current.retry());

    await waitFor(() => expect(result.current.state.status).toBe('success'));
    expect(source).toHaveBeenCalledTimes(2);
  });

  it('la fuente mock resuelve los datos de demostración tras la latencia simulada', async () => {
    jest.useFakeTimers();
    const promise = mockHomeSource();
    jest.runAllTimers();
    await expect(promise).resolves.toBe(homeMock);
    jest.useRealTimers();
  });
});
