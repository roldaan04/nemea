import { Target } from 'lucide-react-native';

import { EmptyState, ErrorState, Screen } from '@/shared/components';
import { pluralize } from '@/shared/util/format';

import { FeaturedCarousel } from './components/FeaturedCarousel';
import { HomeHeader } from './components/HomeHeader';
import { HomeSkeleton } from './components/HomeSkeleton';
import { LeagueSection } from './components/LeagueSection';
import { RecommendedSection } from './components/RecommendedSection';
import type { HomeState } from './types';

export type HomeViewProps = {
  state: HomeState;
  onRetry: () => void;
  onOpenChallenge: (id: string) => void;
  /** Lleva al catálogo para elegir reto (huecos libres, «Ver todos», primer reto). */
  onBrowseChallenges: () => void;
};

/**
 * Inicio (pantallas.md §1), presentacional: recibe el estado y lo pinta. Estados: carga,
 * error, primera vez y contenido. (Sin conexión: pendiente de NetInfo, ver README de la feature.)
 */
export function HomeView({ state, onRetry, onOpenChallenge, onBrowseChallenges }: HomeViewProps) {
  if (state.status === 'loading') {
    return (
      <Screen>
        <HomeSkeleton />
      </Screen>
    );
  }

  if (state.status === 'error') {
    return (
      <Screen>
        <ErrorState
          message="No hemos podido cargar tu inicio. Comprueba tu conexión y vuelve a intentarlo."
          onRetry={onRetry}
        />
      </Screen>
    );
  }

  const { data } = state;
  return (
    <Screen>
      <HomeHeader user={data.user} wallet={data.wallet} />
      <FeaturedCarousel
        challenges={data.featured}
        onOpenChallenge={onOpenChallenge}
        // Un solo CTA primario por pantalla: en «primera vez» lo ocupa «Haz tu primer reto».
        showCta={!data.isFirstTime}
      />
      {data.isFirstTime ? (
        <EmptyState
          icon={Target}
          title="Aún no has hecho ningún reto"
          message={`Tienes ${pluralize(data.league.slots.length, 'hueco', 'huecos')} de Liga esta semana. Elige un reto y empieza a medir.`}
          action={{ label: 'Haz tu primer reto', onPress: onBrowseChallenges }}
        />
      ) : (
        <LeagueSection league={data.league} onChooseChallenge={onBrowseChallenges} />
      )}
      <RecommendedSection
        challenges={data.recommended}
        onOpenChallenge={onOpenChallenge}
        onSeeAll={onBrowseChallenges}
      />
    </Screen>
  );
}
