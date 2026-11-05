import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { createQueryClient } from '@/shared/api/queryClient';

import { challengeDetail, juggling, sprint, triples } from './__fixtures__/challenges';
import { useChallenge, useChallengeCatalog, useChallengeHighlights } from './api';

const mockGet = jest.fn();

// Cliente HTTP simulado; `apiRequest` es el real (errores, 401, contrato de error).
jest.mock('@/shared/api/client', () => ({
  ...jest.requireActual('@/shared/api/client'),
  api: () => ({ GET: mockGet }),
}));

function ok(data: unknown) {
  return { data, response: new Response(JSON.stringify(data), { status: 200 }) };
}

function fail(status: number, code: string) {
  const error = { code, message: 'Error de prueba', details: null };
  return { error, response: new Response(JSON.stringify(error), { status }) };
}

let queryClient: QueryClient;

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}

/** Parámetros de la llamada N-ésima a GET (ruta y query). */
function getCall(index: number): { path: string; query?: Record<string, unknown> } {
  const [path, options] = mockGet.mock.calls[index] as [
    string,
    { params?: { query?: Record<string, unknown> } }?,
  ];
  return { path, query: options?.params?.query };
}

beforeEach(() => {
  mockGet.mockReset();
  queryClient = createQueryClient();
});

// Vacía la caché: si no, sus temporizadores de recolección impiden que Jest termine.
afterEach(() => queryClient.clear());

describe('useChallengeCatalog', () => {
  it.each([
    ['all', undefined],
    ['league', true],
    ['soloFree', false],
  ] as const)('pestaña %s → league_eligible=%s', async (filter, expected) => {
    mockGet.mockResolvedValue(ok({ items: [], next_cursor: null }));

    const { result } = await renderHook(() => useChallengeCatalog(filter), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(getCall(0)).toEqual({
      path: '/challenges',
      query: { league_eligible: expected, limit: 20, cursor: undefined },
    });
  });

  it('pide la página siguiente con el cursor de la anterior y aplana los resultados', async () => {
    mockGet
      .mockResolvedValueOnce(ok({ items: [triples, juggling], next_cursor: 'cursor-1' }))
      .mockResolvedValueOnce(ok({ items: [sprint], next_cursor: null }));

    const { result } = await renderHook(() => useChallengeCatalog('all'), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.hasNextPage).toBe(true);

    await act(async () => {
      await result.current.fetchNextPage();
    });

    await waitFor(() => expect(result.current.data).toHaveLength(3));
    expect(getCall(1).query).toMatchObject({ cursor: 'cursor-1' });
    expect(result.current.data?.map((challenge) => challenge.slug)).toEqual([
      'triples-seguidos',
      'dominio-de-balon',
      '100-metros',
    ]);
    expect(result.current.hasNextPage).toBe(false);
  });

  it('un cursor inválido es un error del listado y no se reintenta', async () => {
    mockGet
      .mockResolvedValueOnce(ok({ items: [triples], next_cursor: 'caducado' }))
      .mockResolvedValueOnce(fail(422, 'invalid_cursor'));

    const { result } = await renderHook(() => useChallengeCatalog('league'), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    await act(async () => {
      await result.current.fetchNextPage();
    });

    await waitFor(() => expect(result.current.isFetchNextPageError).toBe(true));
    expect(result.current.error).toMatchObject({ code: 'invalid_cursor' });
    expect(mockGet).toHaveBeenCalledTimes(2);
  });
});

describe('useChallengeHighlights', () => {
  it('devuelve destacados y recomendados de la API', async () => {
    mockGet.mockResolvedValue(ok({ featured: [triples], recommended: [juggling] }));

    const { result } = await renderHook(() => useChallengeHighlights(), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(getCall(0).path).toBe('/challenges/highlights');
    expect(result.current.data).toEqual({ featured: [triples], recommended: [juggling] });
  });
});

describe('useChallenge', () => {
  it('pide la ficha por id', async () => {
    mockGet.mockResolvedValue(ok(challengeDetail()));

    const { result } = await renderHook(() => useChallenge(triples.id), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/challenges/{challenge_id}', {
      params: { path: { challenge_id: triples.id } },
    });
    expect(result.current.data?.safety).toEqual(['Pista seca.']);
  });

  it('un reto inexistente es un 404 que no se reintenta', async () => {
    mockGet.mockResolvedValue(fail(404, 'challenge_not_found'));

    const { result } = await renderHook(() => useChallenge('no-existe'), { wrapper });
    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(result.current.error).toMatchObject({ status: 404, code: 'challenge_not_found' });
    expect(mockGet).toHaveBeenCalledTimes(1);
  });
});
