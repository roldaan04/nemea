import type { Session } from '@supabase/supabase-js';

import { useSessionStore } from './sessionStore';

const session = { access_token: 't', user: { id: 'u' } } as unknown as Session;

describe('useSessionStore', () => {
  beforeEach(() =>
    useSessionStore.setState({ status: 'loading', session: null, recovering: false }),
  );

  it('pasa a signedIn con sesión y a signedOut sin ella', () => {
    useSessionStore.getState().setSession(session);
    expect(useSessionStore.getState().status).toBe('signedIn');

    useSessionStore.getState().setSession(null);
    expect(useSessionStore.getState().status).toBe('signedOut');
  });

  it('al cerrar sesión se olvida el modo recuperación', () => {
    useSessionStore.getState().setSession(session);
    useSessionStore.getState().setRecovering(true);

    useSessionStore.getState().setSession(null);

    expect(useSessionStore.getState().recovering).toBe(false);
  });
});
