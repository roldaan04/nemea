import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { createQueryClient } from '@/shared/api/queryClient';

import { leagueWeek, participation } from './__fixtures__/participations';
import {
  participationKeys,
  useCreateParticipation,
  useLeagueWeek,
  useMyParticipations,
} from './api';

const mockGet = jest.fn();
const mockPost = jest.fn();

jest.mock('@/shared/api/client', () => ({
  ...jest.requireActual('@/shared/api/client'),
  api: () => ({ GET: mockGet, POST: mockPost }),
}));

const ok = (data: unknown, status = 200) => ({
  data,
  response: new Response(JSON.stringify(data), { status }),
});

let queryClient: QueryClient;
const wrapper = ({ children }: { children: ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
);

beforeEach(() => {
  mockGet.mockReset();
  mockPost.mockReset();
  queryClient = createQueryClient();
});
afterEach(() => queryClient.clear());

it('useLeagueWeek pide la semana de Liga', async () => {
  mockGet.mockResolvedValue(ok(leagueWeek()));

  const { result } = await renderHook(() => useLeagueWeek(), { wrapper });
  await waitFor(() => expect(result.current.isSuccess).toBe(true));

  expect(mockGet).toHaveBeenCalledWith('/league/week');
  expect(result.current.data?.slots_total).toBe(3);
});

it('useMyParticipations pagina con el cursor de la página anterior', async () => {
  mockGet
    .mockResolvedValueOnce(ok({ items: [participation()], next_cursor: 'c1' }))
    .mockResolvedValueOnce(ok({ items: [participation({ id: 'p2' })], next_cursor: null }));

  const { result } = await renderHook(() => useMyParticipations('active'), { wrapper });
  await waitFor(() => expect(result.current.isSuccess).toBe(true));
  // Leer `data` antes: TanStack solo re-renderiza por las propiedades ya leídas.
  expect(result.current.data).toHaveLength(1);
  await act(async () => {
    await result.current.fetchNextPage();
  });

  await waitFor(() => expect(result.current.data).toHaveLength(2));
  expect(mockGet.mock.calls[0]).toEqual([
    '/participations',
    { params: { query: { state: 'active', limit: 20, cursor: undefined } } },
  ]);
  expect(mockGet.mock.calls[1][1].params.query.cursor).toBe('c1');
});

it('crear una participación envía la clave de idempotencia y actualiza la caché', async () => {
  const created = participation();
  mockPost.mockResolvedValue(ok(created, 201));
  const invalidate = jest.spyOn(queryClient, 'invalidateQueries');

  const { result } = await renderHook(() => useCreateParticipation(), { wrapper });
  await act(async () => {
    await result.current.mutateAsync({
      challengeId: created.challenge.id,
      mode: 'league',
      idempotencyKey: 'clave-intencion-1',
    });
  });

  expect(mockPost).toHaveBeenCalledWith('/participations', {
    params: { header: { 'Idempotency-Key': 'clave-intencion-1' } },
    body: { challenge_id: created.challenge.id, mode: 'league' },
  });
  expect(queryClient.getQueryData(participationKeys.detail(created.id))).toEqual(created);
  expect(invalidate).toHaveBeenCalledWith({ queryKey: participationKeys.leagueWeek() });
  expect(invalidate).toHaveBeenCalledWith({
    queryKey: participationKeys.availability(created.challenge.id),
  });
});
