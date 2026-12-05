import { QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { signOut } from '@/features/auth/authService';
import { startAuthSync } from '@/features/auth/authSync';
import { PushSetup } from '@/features/notifications/PushSetup';
import { PendingLinkHandler } from '@/features/social/PendingLinkHandler';
import { CelebrationHost } from '@/features/wallet/components/CelebrationHost';
import { connectQueryManagers, createQueryClient } from '@/shared/api/queryClient';
import { ErrorState, OfflineBanner, Screen } from '@/shared/components';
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
      <View style={styles.root}>
        <OfflineBanner />
        <RootNavigator />
      </View>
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
  // El splash de marca se ve completo una vez por arranque, aunque la sesión cargue antes.
  const [introDone, setIntroDone] = useState(false);
  const finishIntro = useCallback(() => setIntroDone(true), []);

  if (gate === 'loading' || !introDone) return <LoadingSplash onIntroFinished={finishIntro} />;
  if (gate === 'error') {
    return (
      <Screen>
        <ErrorState
          message="No hemos podido cargar tu perfil. Comprueba tu conexión y vuelve a intentarlo."
          onRetry={retry}
          // Sin perfil no hay forma de llegar a «Perfil»: aquí también se puede salir (auditoría I4).
          secondaryAction={{
            label: 'Cerrar sesión',
            onPress: () => void signOut().catch(() => undefined),
          }}
        />
      </Screen>
    );
  }

  // Entrada válida para el estado actual: a ella redirige cualquier ruta protegida.
  const entry = ENTRY_ROUTE[gate];
  return (
    <>
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.bg } }}>
        <Stack.Protected guard={gate === 'signedOut'} redirectTo={entry}>
          <Stack.Screen name="(auth)" />
        </Stack.Protected>
        <Stack.Protected guard={gate === 'needsProfile'} redirectTo={entry}>
          <Stack.Screen name="(setup)" />
        </Stack.Protected>
        <Stack.Protected guard={gate === 'ready'} redirectTo={entry}>
          <Stack.Screen name="(tabs)" />
          {/* Detalle de reto: pantalla de pila sobre las tabs (foto a sangre y CTA fijo, sin tab bar). */}
          <Stack.Screen name="challenges/[id]" />
          <Stack.Screen name="participations/[id]/index" />
          <Stack.Screen name="wallet" />
          {/* Guía «Cómo funciona» y preferencias de avisos (desde Perfil). */}
          <Stack.Screen name="guide" />
          <Stack.Screen name="notification-settings" />
          {/* Perfil de jugador (por id o por usuario, ADR 0011), grupos y bloqueados. */}
          <Stack.Screen name="users/[id]" />
          <Stack.Screen name="players/[username]" />
          <Stack.Screen name="groups/[id]" />
          <Stack.Screen name="groups/new" />
          <Stack.Screen name="blocks" />
          {/* Grabación del intento: pantalla completa, sin gesto atrás (la X pide confirmación). */}
          <Stack.Screen
            name="participations/[id]/record"
            options={{ presentation: 'fullScreenModal', gestureEnabled: false }}
          />
        </Stack.Protected>
        <Stack.Screen name="legal/terms" options={{ presentation: 'modal' }} />
        <Stack.Screen name="legal/privacy" options={{ presentation: 'modal' }} />
        <Stack.Screen name="auth/callback" />
        {/* Enlaces de invitación: existen siempre; sin sesión guardan el enlace (LinkGate). */}
        <Stack.Screen name="join/[code]" />
        <Stack.Screen name="invite/[code]" />
      </Stack>
      {/* Récords, logros, niveles y cierres de temporada pendientes (Fase 6). */}
      <CelebrationHost enabled={gate === 'ready'} />
      {/* Fase 7: push (registro y toques en avisos) e invitaciones abiertas sin sesión. */}
      <PushSetup enabled={gate === 'ready'} />
      <PendingLinkHandler ready={gate === 'ready'} />
    </>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
});
