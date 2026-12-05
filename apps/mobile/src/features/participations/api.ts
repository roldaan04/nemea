import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query';

import { invalidateWallet } from '@/features/wallet/api';
import { api, apiRequest } from '@/shared/api/client';

import type {
  ChallengeAvailability,
  LeagueWeek,
  Participation,
  ParticipationMode,
  ParticipationPage,
  ParticipationStateFilter,
  VideoContentType,
  VideoUploadTicket,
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
  // Entrar en un reto cobra la entrada; una validación da XP, diamantes y celebraciones.
  invalidateWallet(queryClient);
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

/** Empezar el siguiente intento. La clave es la de la intención (un toque en «Empezar»). */
export function useStartAttempt() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ participationId, idempotencyKey }: StartAttemptInput) =>
      apiRequest<Participation>(() =>
        api().POST('/participations/{participation_id}/attempts', {
          params: {
            path: { participation_id: participationId },
            header: { 'Idempotency-Key': idempotencyKey },
          },
        }),
      ),
    onSuccess: (participation) => applyParticipation(queryClient, participation),
  });
}

export type StartAttemptInput = { participationId: string; idempotencyKey: string };

/**
 * Marca en la API que la cámara va a empezar a grabar: desde aquí el intento cuenta como gastado.
 * La cámara solo arranca si responde bien (decisión del 2026-12-05).
 */
export function useStartRecording() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (attemptId: string) =>
      apiRequest<Participation>(() =>
        api().POST('/attempts/{attempt_id}/recording', {
          params: { path: { attempt_id: attemptId } },
        }),
      ),
    onSuccess: (participation) => applyParticipation(queryClient, participation),
  });
}

export const requestVideoUpload = (attemptId: string, contentType: VideoContentType) =>
  apiRequest<VideoUploadTicket>(() =>
    api().POST('/attempts/{attempt_id}/video-upload', {
      params: { path: { attempt_id: attemptId } },
      body: { content_type: contentType },
    }),
  );

export type SubmitResultInput = {
  attemptId: string;
  value: number;
  video: { content_type: VideoContentType; duration_ms: number };
};

/** Registrar el resultado declarado con el vídeo ya subido: queda pendiente de validar. */
export function useSubmitResult() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ attemptId, value, video }: SubmitResultInput) =>
      apiRequest<Participation>(() =>
        api().POST('/attempts/{attempt_id}/result', {
          params: { path: { attempt_id: attemptId } },
          body: { value, video },
        }),
      ),
    onSuccess: (participation) => applyParticipation(queryClient, participation),
  });
}

/**
 * Salir del intento en curso. Sin grabar aún, la API lo libera (no cuenta); grabando o ya grabado,
 * cuenta como gastado (antitrampas).
 */
export function useAbandonAttempt() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (attemptId: string) =>
      apiRequest<Participation>(() =>
        api().POST('/attempts/{attempt_id}/abandon', {
          params: { path: { attempt_id: attemptId } },
        }),
      ),
    onSuccess: (participation) => applyParticipation(queryClient, participation),
  });
}
