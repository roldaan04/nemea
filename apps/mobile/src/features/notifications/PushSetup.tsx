import { useQueryClient } from '@tanstack/react-query';
import { useRouter, type Href } from 'expo-router';
import { useEffect } from 'react';

import { onBeforeSignOut } from '@/features/auth/authService';
import { safeAppPath } from '@/features/social/links';

import { activityKeys } from './api';
import { listenToNotifications, syncPushRegistration, unregisterPush } from './push';

/**
 * Con la app lista (sesión y perfil): renueva el registro push si ya hay permiso, abre la
 * pantalla del aviso pulsado y refresca el feed al recibir uno. No pinta nada.
 */
export function PushSetup({ enabled }: { enabled: boolean }) {
  const router = useRouter();
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!enabled) return undefined;
    // Mejor esfuerzo: sin push la app funciona igual (los avisos siguen en el feed).
    syncPushRegistration().catch(() => undefined);
    const removeHook = onBeforeSignOut(unregisterPush);
    let stop: (() => void) | null = null;
    let cancelled = false;
    void listenToNotifications({
      onOpen: (url) => {
        const path = safeAppPath(url);
        if (path) router.push(path as Href);
      },
      onReceive: () => void queryClient.invalidateQueries({ queryKey: activityKeys.all }),
    }).then((unsubscribe) => {
      if (cancelled) unsubscribe();
      else stop = unsubscribe;
    });
    return () => {
      cancelled = true;
      removeHook();
      stop?.();
    };
  }, [enabled, router, queryClient]);

  return null;
}
