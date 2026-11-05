import { useCallback, useEffect, useState } from 'react';

/**
 * Cuenta atrás en segundos (p. ej. espera para reenviar un código). `start()` la reinicia.
 * Devuelve los segundos restantes; 0 = disponible.
 */
export function useCountdown(seconds: number, startImmediately = false) {
  const [remaining, setRemaining] = useState(startImmediately ? seconds : 0);

  useEffect(() => {
    if (remaining <= 0) return;
    const timer = setTimeout(() => setRemaining((value) => value - 1), 1000);
    return () => clearTimeout(timer);
  }, [remaining]);

  const start = useCallback(() => setRemaining(seconds), [seconds]);
  return { remaining, start };
}
