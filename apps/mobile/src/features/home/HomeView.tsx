import { EmptyState, ErrorState, Screen } from '@/shared/components';

import { FirstRunGuide, type FirstRunGuideProps } from '@/features/guide/components/FirstRunGuide';
import { LeagueSection } from '@/features/league/components/LeagueSection';

import { FeaturedCarousel } from './components/FeaturedCarousel';
import { HomeHeader } from './components/HomeHeader';
import { HomeSkeleton } from './components/HomeSkeleton';
import { RecommendedSection } from './components/RecommendedSection';
import type { HomeState } from './types';

export type HomeViewProps = {
  state: HomeState;
  onRetry: () => void;
  onOpenChallenge: (id: string) => void;
  /** Lleva al catálogo («Ver todos», hueco de Liga libre). */
  onBrowseChallenges: () => void;
  onOpenParticipation: (participationId: string) => void;
  onOpenWallet: () => void;
  /** «Tira para actualizar»: vuelve a pedir retos y semana de Liga. */
  refresh?: { refreshing: boolean; onRefresh: () => void };
  /** Guía de primera entrada; nula si ya jugó o la cerró. */
  firstRun?: FirstRunGuideProps | null;
};

/**
 * Inicio (pantallas.md §1), presentacional: recibe el estado y lo pinta. Estados: carga, error,
 * catálogo vacío y contenido. Sin conexión: aviso global (OfflineBanner) + estado de error.
 */
export function HomeView({
  state,
  onRetry,
  onOpenChallenge,
  onBrowseChallenges,
  onOpenParticipation,
  onOpenWallet,
  refresh,
  firstRun = null,
}: HomeViewProps) {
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
  const isEmpty = data.featured.length === 0 && data.recommended.length === 0;
  return (
    <Screen refresh={refresh}>
      <HomeHeader
        displayName={data.displayName}
        balances={data.balances}
        onOpenWallet={onOpenWallet}
      />
      {firstRun ? <FirstRunGuide {...firstRun} /> : null}
      {isEmpty ? (
        <EmptyState
          icon="challenges"
          title="Los retos están en camino"
          message="Muy pronto podrás elegir tu reto, medirte y subir en el ranking."
        />
      ) : null}
      {data.featured.length > 0 ? (
        <FeaturedCarousel challenges={data.featured} onOpenChallenge={onOpenChallenge} showCta />
      ) : null}
      {data.league ? (
        <LeagueSection
          league={data.league}
          onChooseChallenge={onBrowseChallenges}
          onOpenParticipation={onOpenParticipation}
        />
      ) : null}
      <RecommendedSection
        challenges={data.recommended}
        onOpenChallenge={onOpenChallenge}
        onSeeAll={onBrowseChallenges}
      />
    </Screen>
  );
}
