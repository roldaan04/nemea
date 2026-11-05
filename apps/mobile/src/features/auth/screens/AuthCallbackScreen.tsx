import { useRouter } from 'expo-router';
import * as Linking from 'expo-linking';
import { Mail } from 'lucide-react-native';
import { useEffect, useState } from 'react';

import { EmptyState, Screen } from '@/shared/components';

import { handleAuthCallback } from '../authService';
import { authFailureMessage } from '../messages';

/**
 * Enlace de respaldo de los correos (`nemea://auth/callback?token_hash=…&type=…`). La vía
 * principal es el código de 6 dígitos. Tras verificar, la navegación decide adónde ir; en una
 * recuperación se pasa a fijar la contraseña nueva.
 */
export function AuthCallbackScreen() {
  const router = useRouter();
  const url = Linking.useLinkingURL();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!url) return;
    let active = true;
    handleAuthCallback(url)
      .then((type) => {
        if (active && type === 'recovery') router.replace('/reset-password');
      })
      .catch((failure: unknown) => {
        if (active) setError(authFailureMessage(failure));
      });
    return () => {
      active = false;
    };
  }, [url, router]);

  return (
    <Screen>
      <EmptyState
        icon={Mail}
        title={error ? 'No hemos podido verificar el enlace' : 'Verificando…'}
        message={error ?? 'Un momento, estamos comprobando tu enlace.'}
        action={
          error
            ? { label: 'Ir a iniciar sesión', onPress: () => router.replace('/sign-in') }
            : undefined
        }
      />
    </Screen>
  );
}
