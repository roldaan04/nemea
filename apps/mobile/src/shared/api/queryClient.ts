import NetInfo from '@react-native-community/netinfo';
import { focusManager, onlineManager, QueryClient } from '@tanstack/react-query';
import { AppState, type AppStateStatus } from 'react-native';

import { isApiError } from './errors';

const MAX_RETRIES = 2;

/** Reintenta solo fallos transitorios: nunca errores 4xx (repetirlos no cambia nada). */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (isApiError(error) && error.isClientError) return false;
  return failureCount < MAX_RETRIES;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: shouldRetry, staleTime: 30_000 },
      mutations: { retry: false },
    },
  });
}

let connected = false;

/**
 * Conecta TanStack Query con el estado de red (NetInfo) y con el primer plano de la app
 * (AppState): pausa peticiones sin conexión y refresca al volver a la app. Idempotente.
 */
export function connectQueryManagers(): void {
  if (connected) return;
  connected = true;
  onlineManager.setEventListener((setOnline) =>
    NetInfo.addEventListener((state) => setOnline(state.isConnected !== false)),
  );
  AppState.addEventListener('change', (status: AppStateStatus) => {
    focusManager.setFocused(status === 'active');
  });
}
