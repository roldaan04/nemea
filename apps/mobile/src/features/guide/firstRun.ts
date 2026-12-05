import * as SecureStore from 'expo-secure-store';

/** Marca del dispositivo: la guía de primera entrada ya se cerró o se usó. No es sensible. */
const FIRST_RUN_DISMISSED_KEY = 'first_run_guide_dismissed';

export async function isFirstRunDismissed(): Promise<boolean> {
  try {
    return (await SecureStore.getItemAsync(FIRST_RUN_DISMISSED_KEY)) === '1';
  } catch {
    // Sin almacén: mejor no insistir con la guía en cada arranque.
    return true;
  }
}

export async function dismissFirstRun(): Promise<void> {
  try {
    await SecureStore.setItemAsync(FIRST_RUN_DISMISSED_KEY, '1');
  } catch {
    // No es crítico: como mucho la tarjeta vuelve a salir.
  }
}
