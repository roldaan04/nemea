import { useRouter } from 'expo-router';

import { useChallengeHighlights } from '@/features/challenges/api';
import { useMe } from '@/features/profile/api';
import { failedWithoutData } from '@/shared/api/queryState';

import { HomeView } from './HomeView';
import type { HomeState } from './types';

/** Contenedor de Inicio: conecta datos (API) y navegación con la vista. */
export function HomeScreen() {
  const router = useRouter();
  const highlights = useChallengeHighlights();
  // La puerta de navegación solo muestra Inicio con el perfil ya cargado (estado `ready`).
  const me = useMe();
  const browseChallenges = () => router.navigate('/challenges');
  const openChallenge = (id: string) =>
    router.push({ pathname: '/challenges/[id]', params: { id } });

  let state: HomeState;
  if (highlights.isPending) state = { status: 'loading' };
  else if (failedWithoutData(highlights) || !highlights.data) state = { status: 'error' };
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
      onOpenChallenge={openChallenge}
      onBrowseChallenges={browseChallenges}
    />
  );
}
