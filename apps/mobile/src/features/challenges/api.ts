import { useInfiniteQuery, useQuery } from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';

import type {
  CatalogFilter,
  ChallengeDetail,
  ChallengeHighlights,
  ChallengePage,
  ChallengeSummary,
} from './types';

/*
 * Acceso al catálogo de retos (`/challenges*`) con TanStack Query. El móvil solo muestra: qué
 * retos hay, su orden y cuáles se destacan lo decide la API.
 *
 * Reintentos: los de la configuración global (`shouldRetry`), que nunca repite errores 4xx como
 * `challenge_not_found` (404) o `invalid_cursor` (422).
 */
/** Código de error de la API para un reto inexistente o no publicado (404). */
export const CHALLENGE_NOT_FOUND = 'challenge_not_found';
/** Cursor que ya no vale (p. ej. de otra versión): se reinicia el listado. */
export const INVALID_CURSOR = 'invalid_cursor';
export const CATALOG_PAGE_SIZE = 20;
/** El catálogo cambia poco: 5 min sin volver a pedirlo al cambiar de pantalla. */
export const CATALOG_STALE_TIME_MS = 5 * 60_000;

export const challengeKeys = {
  all: ['challenges'] as const,
  catalog: (filter: CatalogFilter) => ['challenges', 'catalog', filter] as const,
  highlights: () => ['challenges', 'highlights'] as const,
  detail: (id: string) => ['challenges', 'detail', id] as const,
};

/** Pestaña → parámetro `league_eligible` de la API (decisión #22: «Libres» = «Solo libre»). */
const LEAGUE_ELIGIBLE: Record<CatalogFilter, boolean | undefined> = {
  all: undefined,
  league: true,
  soloFree: false,
};

export const fetchCatalogPage = (filter: CatalogFilter, cursor: string | null) =>
  apiRequest<ChallengePage>(() =>
    api().GET('/challenges', {
      params: {
        query: {
          league_eligible: LEAGUE_ELIGIBLE[filter],
          limit: CATALOG_PAGE_SIZE,
          cursor: cursor ?? undefined,
        },
      },
    }),
  );

/**
 * Catálogo paginado de una pestaña. `data` es la lista ya aplanada de todas las páginas cargadas;
 * `fetchNextPage` pide la siguiente con el cursor de la última (ligado a este filtro en la API).
 */
export function useChallengeCatalog(filter: CatalogFilter) {
  return useInfiniteQuery({
    queryKey: challengeKeys.catalog(filter),
    queryFn: ({ pageParam }) => fetchCatalogPage(filter, pageParam),
    initialPageParam: null as string | null,
    // `null` = no hay más páginas (TanStack Query v5).
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    select: (data): ChallengeSummary[] => data.pages.flatMap((page) => page.items),
    staleTime: CATALOG_STALE_TIME_MS,
  });
}

export const fetchChallengeHighlights = () =>
  apiRequest<ChallengeHighlights>(() => api().GET('/challenges/highlights'));

/** Destacados y recomendados de Inicio. */
export function useChallengeHighlights() {
  return useQuery({
    queryKey: challengeKeys.highlights(),
    queryFn: fetchChallengeHighlights,
    staleTime: CATALOG_STALE_TIME_MS,
  });
}

export const fetchChallenge = (id: string) =>
  apiRequest<ChallengeDetail>(() =>
    api().GET('/challenges/{challenge_id}', { params: { path: { challenge_id: id } } }),
  );

/**
 * Ficha completa de un reto. Un 404 (`challenge_not_found`) es un estado de la pantalla.
 * `enabled: false` cuando el id ni siquiera tiene forma válida (no se pide a la API).
 */
export function useChallenge(id: string, { enabled = true }: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: challengeKeys.detail(id),
    queryFn: () => fetchChallenge(id),
    enabled,
    staleTime: CATALOG_STALE_TIME_MS,
  });
}
