import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';

import type {
  ChallengeAvailability,
  LeagueWeek,
  Participation,
  ParticipationMode,
  ParticipationPage,
  ParticipationStateFilter,
} from './types';

/*
 * Liga y participaciones (`/league/week`, `/challenges/{id}/availability`, `/participations*`).
 * El backend decide huecos, disponibilidad y estados; el móvil solo los muestra (CLAUDE.md, 3).
 */
export const PARTICIPATIONS_PAGE_SIZE = 20;

export const participationKeys = {
  all: ['participations'] as const,
  leagueWeek: () => ['participations', 'league-week'] as const,
  availability: (challengeId: string) => ['participations', 'availability', challengeId] as const,
  list: (filter: ParticipationStateFilter | undefined) =>
    ['participations', 'list', filter ?? 'all'] as const,
  detail: (id: string) => ['participations', 'detail', id] as const,
};

export const fetchLeagueWeek = () => apiRequest<LeagueWeek>(() => api().GET('/league/week'));

/** Huecos de Liga de la semana (cuántos hay lo dice el backend, R2). */
export function useLeagueWeek() {
  return useQuery({ queryKey: participationKeys.leagueWeek(), queryFn: fetchLeagueWeek });
}

export const fetchAvailability = (challengeId: string) =>
  apiRequest<ChallengeAvailability>(() =>
    api().GET('/challenges/{challenge_id}/availability', {
      params: { path: { challenge_id: challengeId } },
    }),
  );

/** Qué puede hacer el usuario con un reto: Liga, Libre (con motivo) y participaciones abiertas. */
export function useChallengeAvailability(challengeId: string, enabled = true) {
  return useQuery({
    queryKey: participationKeys.availability(challengeId),
    queryFn: () => fetchAvailability(challengeId),
    enabled,
  });
}

export const fetchParticipationsPage = (
  filter: ParticipationStateFilter | undefined,
  cursor: string | null,
) =>
  apiRequest<ParticipationPage>(() =>
    api().GET('/participations', {
      params: {
        query: { state: filter, limit: PARTICIPATIONS_PAGE_SIZE, cursor: cursor ?? undefined },
      },
    }),
  );

/** «Mis retos» paginado (cursor ligado al filtro en la API). `data` es la lista aplanada. */
export function useMyParticipations(filter?: ParticipationStateFilter) {
  return useInfiniteQuery({
    queryKey: participationKeys.list(filter),
    queryFn: ({ pageParam }) => fetchParticipationsPage(filter, pageParam),
    initialPageParam: null as string | null,
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    select: (data): Participation[] => data.pages.flatMap((page) => page.items),
  });
}

export const fetchParticipation = (id: string) =>
  apiRequest<Participation>(() =>
    api().GET('/participations/{participation_id}', {
      params: { path: { participation_id: id } },
    }),
  );

export function useParticipation(id: string, { enabled = true }: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: participationKeys.detail(id),
    queryFn: () => fetchParticipation(id),
    enabled,
  });
}

/**
 * Tras cualquier cambio en una participación: guarda la versión de la API y marca como antiguos
 * los datos que dependen de ella (semana, disponibilidad del reto, «Mis retos»).
 */
export function applyParticipation(queryClient: QueryClient, participation: Participation) {
  queryClient.setQueryData(participationKeys.detail(participation.id), participation);
  void queryClient.invalidateQueries({ queryKey: participationKeys.leagueWeek() });
  void queryClient.invalidateQueries({
    queryKey: participationKeys.availability(participation.challenge.id),
  });
  void queryClient.invalidateQueries({ queryKey: ['participations', 'list'] });
}

export type CreateParticipationInput = {
  challengeId: string;
  mode: ParticipationMode;
  /** Clave de la intención (ADR 0004 §6): la misma en reintentos y dobles toques. */
  idempotencyKey: string;
};

/** Empezar un reto como Liga o Libre. En Liga el hueco se gasta al confirmar (decisión #2). */
export function useCreateParticipation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ challengeId, mode, idempotencyKey }: CreateParticipationInput) =>
      apiRequest<Participation>(() =>
        api().POST('/participations', {
          params: { header: { 'Idempotency-Key': idempotencyKey } },
          body: { challenge_id: challengeId, mode },
        }),
      ),
    onSuccess: (participation) => applyParticipation(queryClient, participation),
  });
}
