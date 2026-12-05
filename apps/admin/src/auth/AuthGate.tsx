import type { ReactNode } from 'react';

import { LoginScreen } from './LoginScreen';
import { MfaScreen } from './MfaScreen';
import { useAuth } from './AuthProvider';

/** Solo renderiza el panel con contraseña + segundo factor verificados (`aal2`). */
export function AuthGate({ children }: { children: ReactNode }) {
  const { status } = useAuth();
  switch (status) {
    case 'loading':
      return (
        <main className="auth" aria-busy="true">
          <p className="muted">Cargando…</p>
        </main>
      );
    case 'none':
      return <LoginScreen />;
    case 'aal1-enroll':
      return <MfaScreen mode="enroll" />;
    case 'aal1-verify':
      return <MfaScreen mode="verify" />;
    case 'aal2':
      return <>{children}</>;
  }
}
