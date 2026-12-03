import { create } from 'zustand';

/*
 * Enlace de invitación abierto sin sesión (o sin perfil): se guarda aquí y se abre en cuanto la app
 * esté lista (`PendingLinkHandler`). Solo en memoria: si se cierra la app, el usuario vuelve a
 * abrir el enlace.
 */
type PendingLinkState = {
  path: string | null;
  remember: (path: string) => void;
  take: () => string | null;
};

export const usePendingLink = create<PendingLinkState>((set, get) => ({
  path: null,
  remember: (path) => set({ path }),
  take: () => {
    const { path } = get();
    if (path !== null) set({ path: null });
    return path;
  },
}));
