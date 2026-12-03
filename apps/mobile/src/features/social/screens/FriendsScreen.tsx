import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { useUnreadActivity } from '@/features/notifications/api';
import { ActivitySection } from '@/features/notifications/components/ActivitySection';
import { Screen, SegmentedTabs } from '@/shared/components';

import { FriendsSection } from '../components/FriendsSection';
import { GroupsSection } from '../components/GroupsSection';
import type { FriendsTab } from '../types';

const TAB_KEYS: readonly FriendsTab[] = ['friends', 'groups', 'activity'];

function isTab(value: unknown): value is FriendsTab {
  return TAB_KEYS.includes(value as FriendsTab);
}

/** Pestaña Amigos (pantallas.md §7): Amigos · Grupos · Actividad. `?tab=` abre un segmento. */
export function FriendsScreen() {
  const params = useLocalSearchParams<{ tab?: string }>();
  const [tab, setTab] = useState<FriendsTab>(isTab(params.tab) ? params.tab : 'friends');
  const unread = useUnreadActivity().data ?? 0;

  // Un aviso puede abrir `?tab=` con la pestaña ya montada: se ajusta durante el render (patrón
  // recomendado por React). `?tab=requests` cae en «Amigos», donde están las solicitudes.
  const [seenTabParam, setSeenTabParam] = useState(params.tab);
  if (params.tab !== seenTabParam) {
    setSeenTabParam(params.tab);
    if (isTab(params.tab)) setTab(params.tab);
    else if (params.tab === 'requests') setTab('friends');
  }

  const options = [
    { key: 'friends', label: 'Amigos' },
    { key: 'groups', label: 'Grupos' },
    { key: 'activity', label: unread > 0 ? `Actividad · ${unread}` : 'Actividad' },
  ] as const;

  return (
    <Screen title="Amigos" keyboardAware>
      <SegmentedTabs
        options={options}
        selectedKey={tab}
        onChange={setTab}
        accessibilityLabel="Secciones de amigos"
      />
      {tab === 'friends' ? <FriendsSection /> : null}
      {tab === 'groups' ? <GroupsSection /> : null}
      {tab === 'activity' ? <ActivitySection /> : null}
    </Screen>
  );
}
