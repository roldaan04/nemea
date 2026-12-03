import { Redirect } from 'expo-router';
import { useEffect, type ReactNode } from 'react';

import { usePendingLink } from '@/features/social/pendingLink';

import { useAppGate } from './appGate';

/**
 * Para rutas de enlace (invitaciones) que se abren desde fuera: sin sesión o sin perfil, guarda
 * el enlace y lleva a la entrada; `PendingLinkHandler` lo reabre cuando la app esté lista.
 */
export function LinkGate({ path, children }: { path: string; children: ReactNode }) {
  const { gate } = useAppGate();
  const outside = gate === 'signedOut' || gate === 'needsProfile';

  useEffect(() => {
    if (outside) usePendingLink.getState().remember(path);
  }, [outside, path]);

  if (gate === 'ready') return children;
  if (outside) return <Redirect href={gate === 'signedOut' ? '/welcome' : '/create-profile'} />;
  return null;
}
