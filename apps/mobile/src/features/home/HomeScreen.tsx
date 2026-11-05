import { useRouter } from 'expo-router';

import { useChallengeHighlights } from '@/features/challenges/api';
import { useMe } from '@/features/profile/api';

import { HomeView } from './HomeView';
import type { HomeState } from './types';

/**
 * Contenedor de Inicio: conecta datos (API) y navegación con la vista.
 * Abrir un reto lleva al catálogo hasta que exista la pantalla de detalle (Bloque 3, Fase 2).
 */
export function HomeScreen() {
  const router = useRouter();
  const highlights = useChallengeHighlights();
  // La puerta de navegación solo muestra Inicio con el perfil ya cargado (estado `ready`).
  const me = useMe();
  const browseChallenges = () => router.navigate('/challenges');

  let state: HomeState;
  if (highlights.isPending) state = { status: 'loading' };
  else if (highlights.isError) state = { status: 'error' };
  else {
    state = {
      status: 'success',
      data: {
        displayName: me.data?.display_name ?? '',
        featured: highlights.data.featured,
        recommended: highlights.data.recommended,
      },
    };
  }

  return (
    <HomeView
      state={state}
      onRetry={() => void highlights.refetch()}
      onOpenChallenge={browseChallenges}
      onBrowseChallenges={browseChallenges}
    />
  );
}
