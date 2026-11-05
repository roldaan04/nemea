import type { Session } from '@supabase/supabase-js';
import { create } from 'zustand';

export type AuthStatus = 'loading' | 'signedOut' | 'signedIn';

type SessionState = {
  status: AuthStatus;
  session: Session | null;
  /**
   * `true` tras validar un código de recuperación: hay sesión, pero el usuario debe fijar la
   * contraseña nueva antes de entrar en la app.
   */
  recovering: boolean;
  setSession: (session: Session | null) => void;
  setRecovering: (recovering: boolean) => void;
};

/**
 * Estado local de la sesión (Zustand). La fuente de verdad es Supabase Auth: este store solo
 * refleja sus eventos (`onAuthStateChange`) para que la navegación reaccione.
 */
export const useSessionStore = create<SessionState>((set) => ({
  status: 'loading',
  session: null,
  recovering: false,
  setSession: (session) =>
    set((state) => ({
      session,
      status: session ? 'signedIn' : 'signedOut',
      recovering: session ? state.recovering : false,
    })),
  setRecovering: (recovering) => set({ recovering }),
}));
