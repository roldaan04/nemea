import { create } from 'zustand';

/**
 * Datos del formulario de registro que se envían a la API al crear el perfil (tras verificar
 * el email). Solo en MEMORIA: la fecha de nacimiento es privada y no se persiste en el
 * dispositivo. Si la app se cierra entre medias, la pantalla de perfil los vuelve a pedir.
 */
export type PendingRegistration = {
  email: string;
  birthDate: string; // ISO yyyy-mm-dd
  termsAccepted: true;
  marketingOptIn: boolean;
};

type PendingRegistrationState = {
  pending: PendingRegistration | null;
  setPending: (pending: PendingRegistration) => void;
  clear: () => void;
};

export const usePendingRegistration = create<PendingRegistrationState>((set) => ({
  pending: null,
  setPending: (pending) => set({ pending }),
  clear: () => set({ pending: null }),
}));
