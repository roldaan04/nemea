import * as SecureStore from 'expo-secure-store';

/** Marcas no sensibles del dispositivo (p. ej. onboarding visto). Nunca bloquean la UI. */
const ONBOARDING_SEEN_KEY = 'onboarding_seen';

export async function hasSeenOnboarding(): Promise<boolean> {
  try {
    return (await SecureStore.getItemAsync(ONBOARDING_SEEN_KEY)) === '1';
  } catch {
    // Sin almacén disponible: se muestra el onboarding completo (comportamiento por defecto).
    return false;
  }
}

export async function markOnboardingSeen(): Promise<void> {
  try {
    await SecureStore.setItemAsync(ONBOARDING_SEEN_KEY, '1');
  } catch {
    // No es crítico: como mucho se volverá a ver el onboarding.
  }
}
