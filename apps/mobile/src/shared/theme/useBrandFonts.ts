import { useFonts } from 'expo-font';
import { useEffect } from 'react';

import { fontAssets } from './fonts';

/**
 * Carga Sora e Inter y devuelve `true` cuando la UI puede renderizarse.
 *
 * Si la carga falla, la app continúa con la fuente del sistema (mejor degradar que bloquear
 * en el splash) y se registra el error con contexto.
 */
export function useBrandFonts(): boolean {
  const [loaded, error] = useFonts(fontAssets);

  useEffect(() => {
    if (error) {
      console.warn(
        '[theme] No se pudieron cargar las fuentes de marca; se usa la del sistema.',
        error,
      );
    }
  }, [error]);

  return loaded || error !== null;
}
