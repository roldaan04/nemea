import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useApi } from '@/api/ApiProvider';
import { unwrap } from '@/api/client';

import type { QueueFilters } from './types';

/** Los enlaces firmados duran 10 min: la cola se renueva antes de que caduquen. */
export const QUEUE_REFRESH_MS = 8 * 60_000;
export const QUEUE_PAGE_SIZE = 50;

export const reviewKeys = {
  all: ['admin'] as const,
  me: () => ['admin', 'me'] as const,
  queue: (filters: QueueFilters) => ['admin', 'queue', filters.mode, filters.challengeId] as const,
  history: () => ['admin', 'history'] as const,
};

export function useStaffMe(enabled: boolean) {
  const api = useApi();
  return useQuery({
    queryKey: reviewKeys.me(),
    queryFn: () => unwrap(api.GET('/admin/me')),
    enabled,
    retry: false,
  });
}

export function useReviewQueue(filters: QueueFilters) {
  const api = useApi();
  return useQuery({
    queryKey: reviewKeys.queue(filters),
    queryFn: () =>
      unwrap(
        api.GET('/admin/attempts', {
          params: {
            query: {
              limit: QUEUE_PAGE_SIZE,
              ...(filters.mode ? { mode: filters.mode } : {}),
              ...(filters.challengeId ? { challenge_id: filters.challengeId } : {}),
            },
          },
        }),
      ),
    refetchInterval: QUEUE_REFRESH_MS,
  });
}

export function useReviewHistory() {
  const api = useApi();
  return useQuery({
    queryKey: reviewKeys.history(),
    queryFn: () => unwrap(api.GET('/admin/reviews', { params: { query: { limit: 100 } } })),
  });
}

function useInvalidateReview() {
  const client = useQueryClient();
  return () =>
    Promise.all([
      client.invalidateQueries({ queryKey: ['admin', 'queue'] }),
      client.invalidateQueries({ queryKey: reviewKeys.history() }),
    ]);
}

export function useValidateAttempt() {
  const api = useApi();
  const invalidate = useInvalidateReview();
  return useMutation({
    mutationFn: ({ attemptId, value }: { attemptId: string; value: number | null }) =>
      unwrap(
        api.POST('/admin/attempts/{attempt_id}/validate', {
          params: { path: { attempt_id: attemptId } },
          body: value === null ? {} : { value },
        }),
      ),
    onSettled: invalidate,
  });
}

export function useRejectAttempt() {
  const api = useApi();
  const invalidate = useInvalidateReview();
  return useMutation({
    mutationFn: ({ attemptId, reason }: { attemptId: string; reason: string }) =>
      unwrap(
        api.POST('/admin/attempts/{attempt_id}/reject', {
          params: { path: { attempt_id: attemptId } },
          body: { reason },
        }),
      ),
    onSettled: invalidate,
  });
}
