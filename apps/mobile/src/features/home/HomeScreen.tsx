import { useRouter } from 'expo-router';

import { useChallengeHighlights } from '@/features/challenges/api';
import { toLeagueWeek } from '@/features/league/types';
import { useLeagueWeek } from '@/features/participations/api';
import { useMe } from '@/features/profile/api';
import { useWallet } from '@/features/wallet/api';
import { failedWithoutData } from '@/shared/api/queryState';

import { HomeView } from './HomeView';
import type { HomeState } from './types';

/** Contenedor de Inicio: conecta datos (API) y navegación con la vista. */
export function HomeScreen() {
  const router = useRouter();
  const highlights = useChallengeHighlights();
  const leagueWeek = useLeagueWeek();
  // La puerta de navegación solo muestra Inicio con el perfil ya cargado (estado `ready`).
  const me = useMe();
  const wallet = useWallet();
  const openWallet = () => router.push('/wallet');
  const browseChallenges = () => router.navigate('/challenges');
  const openChallenge = (id: string) =>
    router.push({ pathname: '/challenges/[id]', params: { id } });
  const openParticipation = (id: string) =>
    router.push({ pathname: '/participations/[id]', params: { id } });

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
        league: leagueWeek.data ? toLeagueWeek(leagueWeek.data) : null,
        balances: wallet.data
          ? { coins: wallet.data.coins, diamonds: wallet.data.diamonds, level: wallet.data.level }
          : null,
      },
    };
  }

  return (
    <HomeView
      state={state}
      onRetry={() => void highlights.refetch()}
      onOpenChallenge={openChallenge}
      onBrowseChallenges={browseChallenges}
      onOpenParticipation={openParticipation}
      onOpenWallet={openWallet}
      refresh={{
        refreshing: highlights.isRefetching,
        onRefresh: () => {
          void highlights.refetch();
          void leagueWeek.refetch();
          void wallet.refetch();
        },
      }}
    />
  );
}
