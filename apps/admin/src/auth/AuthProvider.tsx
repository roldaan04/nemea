import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import type { Assurance, AuthGateway } from './gateway';
import { useIdleTimeout } from './useIdleTimeout';

export type SignOutReason = 'user' | 'idle' | 'expired' | 'no_access';

type AuthState = {
  status: Assurance | 'loading';
  gateway: AuthGateway;
  /** Por qué se cerró la última sesión (para explicarlo en el login). */
  lastSignOut: SignOutReason | null;
  refresh: () => Promise<void>;
  signOut: (reason: SignOutReason) => Promise<void>;
};

const AuthContext = createContext<AuthState | null>(null);

/**
 * Estado de la sesión del panel. Solo se entra con `aal2` (contraseña + TOTP): la API lo exige
 * igualmente, esto solo guía al revisor. Tras `idleTimeoutMs` sin actividad, se cierra la sesión.
 */
export function AuthProvider({
  gateway,
  idleTimeoutMs,
  onSignedOut,
  children,
}: {
  gateway: AuthGateway;
  idleTimeoutMs: number;
  /** Borra cachés (p. ej. TanStack Query) para no dejar datos de la sesión anterior. */
  onSignedOut: () => void;
  children: ReactNode;
}) {
  const [status, setStatus] = useState<AuthState['status']>('loading');
  const [lastSignOut, setLastSignOut] = useState<SignOutReason | null>(null);

  const refresh = useCallback(async () => {
    setStatus(await gateway.assurance());
  }, [gateway]);

  const signOut = useCallback(
    async (reason: SignOutReason) => {
      setLastSignOut(reason);
      await gateway.signOut();
      onSignedOut();
      setStatus('none');
    },
    [gateway, onSignedOut],
  );

  useEffect(() => {
    let active = true;
    const sync = () =>
      void gateway.assurance().then((next) => {
        if (active) setStatus(next);
      });
    sync();
    const unsubscribe = gateway.onChange(sync);
    return () => {
      active = false;
      unsubscribe();
    };
  }, [gateway]);

  useIdleTimeout(status !== 'none' && status !== 'loading', idleTimeoutMs, () => {
    void signOut('idle');
  });

  const value = useMemo(
    () => ({ status, gateway, lastSignOut, refresh, signOut }),
    [status, gateway, lastSignOut, refresh, signOut],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth fuera de AuthProvider');
  return value;
}
