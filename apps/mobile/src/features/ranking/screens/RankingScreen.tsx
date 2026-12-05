import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';

import { useLeagueWeek } from '@/features/participations/api';
import { failedWithoutData } from '@/shared/api/queryState';

import { useAllTimeRanking, useFriendsRanking, useSeasonRanking } from '../api';
import { ChallengeRankingPanel } from '../components/ChallengeRankingPanel';
import { WeekLeaders } from '../components/WeekLeaders';
import type { RankingTab } from '../types';

import { RankingView, type RankingState } from './RankingView';

/** Contenedor de Ranking: elige la consulta según la pestaña y la pasa a la vista. */
export function RankingScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ tab?: string }>();
  const [tab, setTab] = useState<RankingTab>(params.tab === 'friends' ? 'friends' : 'monthly');
  const season = useSeasonRanking(tab === 'monthly');
  const allTime = useAllTimeRanking(tab === 'allTime');
  const friends = useFriendsRanking('season', tab === 'friends');
  const week = useLeagueWeek();
  // Reto elegido desde «Líderes de la semana»: abre «Por reto» con él.
  const [focusChallengeId, setFocusChallengeId] = useState<string | null>(null);
  // «Por reto» trae sus propias consultas; aquí se deja la mensual como referencia inactiva.
  const query = { monthly: season, allTime, friends, byChallenge: season }[tab];

  // Avisos «te han superado» abren `/ranking?tab=friends`, también con la pestaña ya montada.
  // Se ajusta durante el render (patrón recomendado por React) en vez de en un efecto.
  const [seenTabParam, setSeenTabParam] = useState(params.tab);
  if (params.tab !== seenTabParam) {
    setSeenTabParam(params.tab);
    if (params.tab === 'friends') setTab('friends');
  }

  const openPlayer = (username: string) =>
    router.push({ pathname: '/players/[username]', params: { username } });
  const browseLeague = () => router.navigate('/challenges?tab=league');
  const openChallengeRanking = (challengeId: string) => {
    setFocusChallengeId(challengeId);
    setTab('byChallenge');
  };

  let state: RankingState;
  if (failedWithoutData(query)) state = { status: 'error' };
  else if (!query.data) state = { status: 'loading' };
  else state = { status: 'success', ranking: query.data };

  return (
    <RankingView
      tab={tab}
      onChangeTab={setTab}
      state={state}
      now={new Date()}
      onRetry={() => void query.refetch()}
      onBrowseChallenges={browseLeague}
      onInviteFriends={() => router.navigate('/friends')}
      onOpenPlayer={openPlayer}
      challengePanel={
        <ChallengeRankingPanel
          key={focusChallengeId ?? 'first'}
          initialChallengeId={focusChallengeId}
          onOpenPlayer={openPlayer}
          onBrowseChallenges={browseLeague}
        />
      }
      leagueSlots={week.data ? { used: week.data.slots_used, total: week.data.slots_total } : null}
      weekLeaders={<WeekLeaders onOpenChallenge={openChallengeRanking} />}
      refresh={{ refreshing: query.isRefetching, onRefresh: () => void query.refetch() }}
    />
  );
}
