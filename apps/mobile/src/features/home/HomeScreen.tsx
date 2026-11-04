import { useRouter } from 'expo-router';

import { HomeView } from './HomeView';
import { useHomeData } from './useHomeData';

/**
 * Contenedor de Inicio: conecta datos y navegación con la vista.
 * En la Fase 0 el detalle de reto aún no existe (Fase 2): abrir un reto lleva al catálogo.
 */
export function HomeScreen() {
  const router = useRouter();
  const { state, retry } = useHomeData();
  const browseChallenges = () => router.navigate('/challenges');

  return (
    <HomeView
      state={state}
      onRetry={retry}
      onOpenChallenge={browseChallenges}
      onBrowseChallenges={browseChallenges}
    />
  );
}
