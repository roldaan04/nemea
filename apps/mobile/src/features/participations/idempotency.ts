import { randomUUID } from 'expo-crypto';
import { useCallback, useState } from 'react';

/** Clave de idempotencia (UUID v4 sin guiones: cumple `[A-Za-z0-9_-]{8,100}` de la API). */
export const newIdempotencyKey = (): string => randomUUID().replaceAll('-', '');

/**
 * Una clave por intención del usuario (ADR 0004 §6): se crea al abrir la confirmación y se
 * reutiliza en reintentos y dobles toques; `renew` empieza una intención nueva tras el éxito.
 */
export function useIntentKey(): { key: string; renew: () => void } {
  const [key, setKey] = useState(newIdempotencyKey);
  const renew = useCallback(() => setKey(newIdempotencyKey()), []);
  return { key, renew };
}
