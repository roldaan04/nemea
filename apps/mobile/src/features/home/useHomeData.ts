import { useCallback, useEffect, useState } from 'react';

import { homeMock } from './mocks';
import type { HomeState, HomeSummary } from './types';

/** Latencia simulada para que la demo muestre el estado de carga. */
const MOCK_LATENCY_MS = 600;

/** Fuente de datos de Inicio. En la Fase 0 es un mock; después, una llamada a la API. */
export type HomeSource = () => Promise<HomeSummary>;

export const mockHomeSource: HomeSource = () =>
  new Promise((resolve) => setTimeout(() => resolve(homeMock), MOCK_LATENCY_MS));

/**
 * Carga los datos de Inicio y expone `{ state, retry }`.
 *
 * Tiene a propósito la misma forma que tendrá con TanStack Query (estado + reintento), para que
 * la pantalla no cambie cuando se conecte la API.
 */
export function useHomeData(source: HomeSource = mockHomeSource): {
  state: HomeState;
  retry: () => void;
} {
  const [state, setState] = useState<HomeState>({ status: 'loading' });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    source()
      .then((data) => {
        if (active) setState({ status: 'success', data });
      })
      .catch(() => {
        if (active) setState({ status: 'error' });
      });
    return () => {
      active = false;
    };
  }, [source, attempt]);

  const retry = useCallback(() => {
    setState({ status: 'loading' });
    setAttempt((n) => n + 1);
  }, []);

  return { state, retry };
}
