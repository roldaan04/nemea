import { create } from 'zustand';

/**
 * Grabación pendiente de enviar por intento (estado local, solo en memoria).
 *
 * Un intento se graba UNA vez (antitrampas: no se puede repetir la grabación hasta que salga
 * bien). Si el usuario sale de la pantalla antes de enviar o falla la subida, la grabación sigue
 * aquí para reintentar. Si la app se cierra, se pierde: el intento queda en curso y solo se puede
 * abandonar (ADR 0005).
 */
export type PendingRecording = { uri: string; durationMs: number };

type RecordingsState = {
  byAttempt: Record<string, PendingRecording>;
  save: (attemptId: string, recording: PendingRecording) => void;
  clear: (attemptId: string) => void;
};

export const useRecordings = create<RecordingsState>((set) => ({
  byAttempt: {},
  save: (attemptId, recording) =>
    set((state) => ({ byAttempt: { ...state.byAttempt, [attemptId]: recording } })),
  clear: (attemptId) =>
    set((state) => {
      const { [attemptId]: _removed, ...rest } = state.byAttempt;
      return { byAttempt: rest };
    }),
}));
