import { useRouter } from 'expo-router';
import { useState } from 'react';

import { failedWithoutData } from '@/shared/api/queryState';

import { useAllTimeRanking, useSeasonRanking } from '../api';
import type { RankingTab } from '../types';

import { RankingView, type RankingState } from './RankingView';

/** Contenedor de Ranking: elige la consulta según la pestaña y la pasa a la vista. */
export function RankingScreen() {
  const router = useRouter();
  const [tab, setTab] = useState<RankingTab>('monthly');
  const season = useSeasonRanking(tab === 'monthly');
  const allTime = useAllTimeRanking(tab === 'allTime');
  const query = tab === 'allTime' ? allTime : season;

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
      onBrowseChallenges={() => router.navigate('/challenges')}
      refresh={{ refreshing: query.isRefetching, onRefresh: () => void query.refetch() }}
    />
  );
}
