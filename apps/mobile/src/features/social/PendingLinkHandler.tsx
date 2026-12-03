import { useRouter, type Href } from 'expo-router';
import { useEffect } from 'react';

import { usePendingLink } from './pendingLink';

/** Abre la invitación que llegó antes de tener sesión, en cuanto la app está lista. */
export function PendingLinkHandler({ ready }: { ready: boolean }) {
  const router = useRouter();
  const path = usePendingLink((state) => state.path);

  useEffect(() => {
    if (!ready || path === null) return;
    const next = usePendingLink.getState().take();
    if (next) router.push(next as Href);
  }, [ready, path, router]);

  return null;
}
