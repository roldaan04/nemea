import { useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { Target } from 'lucide-react-native';
import { useState } from 'react';

import { EmptyState, Screen, SegmentedTabs } from '@/shared/components';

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

/**
 * Catálogo de retos. «Mis retos» muestra su estado vacío sin llamar a la API: las
 * participaciones llegan en la Fase 3.
 */
export function ChallengesScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<CatalogTab>('all');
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
        <EmptyState
          icon={Target}
          title="Aún no has hecho ningún reto"
          message="Elige uno y empieza a medir."
          action={{ label: 'Ver todos los retos', onPress: () => setTab('all') }}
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
