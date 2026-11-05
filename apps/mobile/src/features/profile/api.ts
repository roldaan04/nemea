import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api, apiRequest } from '@/shared/api/client';
import { isApiError } from '@/shared/api/errors';
import { shouldRetry } from '@/shared/api/queryClient';
import type { components } from '@/shared/api/schema';

/**
 * Acceso a los endpoints de perfil (`/me`, `/me/profile`, disponibilidad de username) con
 * TanStack Query. Los tipos salen del OpenAPI de la API: si el contrato cambia, no compila.
 */
export type Me = components['schemas']['MeResponse'];
export type ProfileCreate = components['schemas']['ProfileCreate'];
export type ProfileUpdate = components['schemas']['ProfileUpdate'];
export type UsernameAvailability = components['schemas']['UsernameAvailability'];

export const PROFILE_NOT_FOUND = 'profile_not_found';
export const meQueryKey = ['me'] as const;

export const fetchMe = () => apiRequest<Me>(() => api().GET('/me'));

export function useMe({ enabled = true }: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: meQueryKey,
    queryFn: fetchMe,
    enabled,
    // 404 profile_not_found es un estado válido (perfil por crear), no un fallo a reintentar.
    retry: (failureCount, error) =>
      !isApiError(error, PROFILE_NOT_FOUND) && shouldRetry(failureCount, error),
  });
}

export function useCreateProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: ProfileCreate) => apiRequest<Me>(() => api().POST('/me/profile', { body })),
    onSuccess: (me) => queryClient.setQueryData(meQueryKey, me),
  });
}

export function useUpdateProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: ProfileUpdate) => apiRequest<Me>(() => api().PATCH('/me', { body })),
    onSuccess: (me) => queryClient.setQueryData(meQueryKey, me),
  });
}

/** Borra la cuenta en la API (perfil + usuario de Supabase Auth). El cierre de sesión lo hace
 * quien la llama, porque el token ya no servirá para nada más. */
export function useDeleteAccount() {
  return useMutation({
    mutationFn: () => apiRequest<void>(() => api().DELETE('/me')),
  });
}

export const fetchUsernameAvailability = (username: string) =>
  apiRequest<UsernameAvailability>(() =>
    api().GET('/usernames/{username}/availability', { params: { path: { username } } }),
  );

export function useUsernameAvailability(username: string, enabled: boolean) {
  return useQuery({
    queryKey: ['username-availability', username],
    queryFn: () => fetchUsernameAvailability(username),
    enabled,
    staleTime: 10_000,
  });
}
