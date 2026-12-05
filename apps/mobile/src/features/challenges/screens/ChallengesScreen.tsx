import { useQueryClient } from '@tanstack/react-query';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';

import { MyParticipationsList } from '@/features/participations/components/MyParticipationsList';
import { Screen, SegmentedTabs } from '@/shared/components';

import { challengeKeys, useChallengeCatalog } from '../api';
import { CatalogList } from '../components/CatalogList';
import type { CatalogFilter } from '../types';

type CatalogTab = CatalogFilter | 'mine';

/** Pestañas del catálogo (pantallas.md §2). «Libres» = retos «Solo libre» (decisión #22). */
const TABS = [
  { key: 'all', label: 'Todos' },
  { key: 'league', label: 'Liga' },
  { key: 'soloFree', label: 'Libres' },
  { key: 'mine', label: 'Mis retos' },
] as const;

/** `?tab=` que abre una pestaña desde fuera: «Ver mis retos» (Perfil) o «Jugar reto de Liga». */
function tabFromParam(param: string | undefined): CatalogTab | null {
  return param === 'mine' || param === 'league' ? param : null;
}

/** Catálogo de retos y «Mis retos» (participaciones propias, Fase 3). */
export function ChallengesScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const params = useLocalSearchParams<{ tab?: string }>();
  const [tab, setTab] = useState<CatalogTab>(tabFromParam(params.tab) ?? 'all');
  // «Ver mis retos» (Perfil) abre `/challenges?tab=mine`, también con la pestaña ya montada.
  const [seenTabParam, setSeenTabParam] = useState(params.tab);
  if (params.tab !== seenTabParam) {
    setSeenTabParam(params.tab);
    const fromParam = tabFromParam(params.tab);
    if (fromParam) setTab(fromParam);
  }
  // Los hooks no pueden ser condicionales: en «Mis retos» se mantiene la caché de «Todos».
  const filter: CatalogFilter = tab === 'mine' ? 'all' : tab;
  const catalog = useChallengeCatalog(filter);

  const openChallenge = (id: string) =>
    router.push({ pathname: '/challenges/[id]', params: { id } });
  const restart = () => void queryClient.resetQueries({ queryKey: challengeKeys.catalog(filter) });

  return (
    <Screen title="Retos" scroll={false}>
      <SegmentedTabs
        options={TABS}
        selectedKey={tab}
        onChange={setTab}
        accessibilityLabel="Filtro de retos"
      />
      {tab === 'mine' ? (
        <MyParticipationsList
          onOpenParticipation={(participation) =>
            router.push({ pathname: '/participations/[id]', params: { id: participation.id } })
          }
          onBrowseChallenges={() => setTab('all')}
        />
      ) : (
        <CatalogList
          filter={filter}
          catalog={catalog}
          onOpenChallenge={openChallenge}
          onRestart={restart}
        />
      )}
    </Screen>
  );
}
