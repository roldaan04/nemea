import type { QueryClient } from '@tanstack/react-query';
import { AppState } from 'react-native';

import { configureApiAuth } from '@/shared/api/client';

import { usePendingRegistration } from './pendingRegistration';
import { useSessionStore } from './sessionStore';
import { getSupabase } from './supabase';

/**
 * Conecta Supabase Auth con la app:
 * - refleja la sesión en `useSessionStore` (incluido el evento inicial `INITIAL_SESSION`);
 * - registra en el cliente HTTP cómo obtener y renovar el token;
 * - renueva el token solo con la app en primer plano (recomendación de supabase-js en RN);
 * - al cerrar sesión borra la caché de datos del usuario.
 *
 * Devuelve una función para desconectar (efecto de React).
 */
export function startAuthSync(queryClient: QueryClient): () => void {
  const supabase = getSupabase();
  const store = useSessionStore.getState();

  configureApiAuth({
    getAccessToken: async () =>
      (await supabase.auth.getSession()).data.session?.access_token ?? null,
    refreshSession: async () => !(await supabase.auth.refreshSession()).error,
    onSessionExpired: async () => {
      await supabase.auth.signOut({ scope: 'local' });
    },
  });

  // Importante: no llamar a métodos de supabase dentro de este callback (puede bloquearse).
  const { data } = supabase.auth.onAuthStateChange((event, session) => {
    if (event === 'PASSWORD_RECOVERY') store.setRecovering(true);
    if (event === 'SIGNED_OUT') {
      queryClient.clear();
      usePendingRegistration.getState().clear();
    }
    store.setSession(session);
  });

  if (AppState.currentState === 'active') supabase.auth.startAutoRefresh();
  const appState = AppState.addEventListener('change', (status) => {
    if (status === 'active') supabase.auth.startAutoRefresh();
    else supabase.auth.stopAutoRefresh();
  });

  return () => {
    data.subscription.unsubscribe();
    appState.remove();
  };
}
