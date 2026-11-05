import { QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { useEffect, useState } from 'react';

import { startAuthSync } from '@/features/auth/authSync';
import { connectQueryManagers, createQueryClient } from '@/shared/api/queryClient';
import { ErrorState, Screen } from '@/shared/components';
import { colors } from '@/shared/theme';

import { useAppGate } from './appGate';
import { LoadingSplash } from './LoadingSplash';

/** Proveedores de datos y sincronización de sesión. Solo se monta con configuración válida. */
export function AppRoot() {
  const [queryClient] = useState(createQueryClient);

  useEffect(() => {
    connectQueryManagers();
    return startAuthSync(queryClient);
  }, [queryClient]);

  return (
    <QueryClientProvider client={queryClient}>
      <RootNavigator />
    </QueryClientProvider>
  );
}

const ENTRY_ROUTE = {
  signedOut: '/welcome',
  needsProfile: '/create-profile',
  ready: '/',
} as const;

/**
 * Navegación protegida por sesión (Expo Router `Stack.Protected`): cada grupo solo existe
 * cuando su guarda es cierta; al cambiar la sesión, el router redirige solo.
 */
export function RootNavigator() {
  const { gate, retry } = useAppGate();

  if (gate === 'loading') return <LoadingSplash />;
  if (gate === 'error') {
    return (
      <Screen>
        <ErrorState
          message="No hemos podido cargar tu perfil. Comprueba tu conexión y vuelve a intentarlo."
          onRetry={retry}
        />
      </Screen>
    );
  }

  // Entrada válida para el estado actual: a ella redirige cualquier ruta protegida.
  const entry = ENTRY_ROUTE[gate];
  return (
    <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.bg } }}>
      <Stack.Protected guard={gate === 'signedOut'} redirectTo={entry}>
        <Stack.Screen name="(auth)" />
      </Stack.Protected>
      <Stack.Protected guard={gate === 'needsProfile'} redirectTo={entry}>
        <Stack.Screen name="(setup)" />
      </Stack.Protected>
      <Stack.Protected guard={gate === 'ready'} redirectTo={entry}>
        <Stack.Screen name="(tabs)" />
      </Stack.Protected>
      <Stack.Screen name="legal/terms" options={{ presentation: 'modal' }} />
      <Stack.Screen name="legal/privacy" options={{ presentation: 'modal' }} />
      <Stack.Screen name="auth/callback" />
    </Stack>
  );
}
