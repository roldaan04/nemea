import { useRouter } from 'expo-router';

import { useMe } from '@/features/profile/api';

import { HomeView } from './HomeView';
import type { HomeState } from './types';
import { useHomeData } from './useHomeData';

/**
 * Contenedor de Inicio: conecta datos y navegación con la vista.
 * El saludo usa el nombre visible real (`/me`); nivel, saldos y retos siguen siendo datos de
 * demostración hasta sus fases. Abrir un reto lleva al catálogo hasta que exista el detalle.
 */
export function HomeScreen() {
  const router = useRouter();
  const { state, retry } = useHomeData();
  const me = useMe();
  const browseChallenges = () => router.navigate('/challenges');

  const withRealName: HomeState =
    state.status === 'success' && me.data
      ? {
          ...state,
          data: { ...state.data, user: { ...state.data.user, firstName: me.data.display_name } },
        }
      : state;

  return (
    <HomeView
      state={withRealName}
      onRetry={retry}
      onOpenChallenge={browseChallenges}
      onBrowseChallenges={browseChallenges}
    />
  );
}
