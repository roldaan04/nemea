import { useRouter, type Href } from 'expo-router';
import { useCallback } from 'react';

/** Volver atrás o, si la pantalla se abrió desde un enlace (sin historial), a `fallback`. */
export function useGoBack(fallback: Href = '/friends') {
  const router = useRouter();
  return useCallback(
    () => (router.canGoBack() ? router.back() : router.replace(fallback)),
    [router, fallback],
  );
}
