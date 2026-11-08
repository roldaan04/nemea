import { useSessionStore, type AuthStatus } from '@/features/auth/sessionStore';
import { PROFILE_NOT_FOUND, useMe } from '@/features/profile/api';
import { isApiError } from '@/shared/api/errors';

/**
 * Qué parte de la app puede ver el usuario. Lo usa el layout raíz con `Stack.Protected`.
 *
 * - `loading`: restaurando sesión o comprobando el perfil (se muestra el splash).
 * - `signedOut`: onboarding, registro, login y recuperación (también durante la recuperación de
 *   contraseña, aunque ya haya sesión temporal).
 * - `needsProfile`: sesión válida pero sin perfil en la API → «Crea tu perfil».
 * - `ready`: la app (tabs).
 * - `error`: no se pudo comprobar el perfil (red, servidor) → pantalla de error con reintento.
 *   Solo si aún no había perfil cargado: un refresco fallido con perfil no saca de la app
 *   (auditoría I4).
 */
export type AppGate = 'loading' | 'signedOut' | 'needsProfile' | 'ready' | 'error';

export type GateInput = {
  authStatus: AuthStatus;
  recovering: boolean;
  meStatus: 'pending' | 'error' | 'success';
  meError: unknown;
  /** Ya se cargó el perfil alguna vez (TanStack conserva los datos tras un refresco fallido). */
  hasProfile: boolean;
};

export function resolveGate({
  authStatus,
  recovering,
  meStatus,
  meError,
  hasProfile,
}: GateInput): AppGate {
  if (authStatus === 'loading') return 'loading';
  if (authStatus === 'signedOut' || recovering) return 'signedOut';
  if (meStatus === 'pending') return 'loading';
  if (meStatus === 'error') {
    if (isApiError(meError, PROFILE_NOT_FOUND)) return 'needsProfile';
    return hasProfile ? 'ready' : 'error';
  }
  return 'ready';
}

export function useAppGate(): { gate: AppGate; retry: () => void } {
  const authStatus = useSessionStore((state) => state.status);
  const recovering = useSessionStore((state) => state.recovering);
  const me = useMe({ enabled: authStatus === 'signedIn' && !recovering });
  const gate = resolveGate({
    authStatus,
    recovering,
    meStatus: me.status,
    meError: me.error,
    hasProfile: me.data !== undefined,
  });
  return { gate, retry: () => void me.refetch() };
}
