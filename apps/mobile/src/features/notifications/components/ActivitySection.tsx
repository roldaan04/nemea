import { useRouter, type Href } from 'expo-router';
import { Bell } from 'lucide-react-native';
import { useEffect } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { safeAppPath } from '@/features/social/links';
import { failedWithoutData } from '@/shared/api/queryState';
import { Button, EmptyState, ErrorState, Skeleton } from '@/shared/components';
import { colors, space } from '@/shared/theme';

import { useActivity, useMarkActivityRead, useUnreadActivity } from '../api';

import { ActivityRow } from './ActivityRow';
import { PushPrompt } from './PushPrompt';

/** Segmento «Actividad»: avisos sociales y competitivos. Al abrirlo, se marcan como leídos. */
export function ActivitySection() {
  const router = useRouter();
  const activity = useActivity();
  const unread = useUnreadActivity();
  const markRead = useMarkActivityRead();
  const hasUnread = (unread.data ?? 0) > 0;

  useEffect(() => {
    // Se marca al ver los avisos; la lista conserva el resaltado hasta el siguiente refresco.
    if (hasUnread && activity.data && !markRead.isPending) markRead.mutate();
  }, [hasUnread, activity.data, markRead]);

  return (
    <View style={styles.section}>
      <PushPrompt />
      <Content
        state={activity}
        onOpen={(link) => {
          const path = safeAppPath(link);
          if (path) router.push(path as Href);
        }}
      />
    </View>
  );
}

function Content({
  state,
  onOpen,
}: {
  state: ReturnType<typeof useActivity>;
  onOpen: (link: string) => void;
}) {
  if (state.isPending) {
    return (
      <View accessibilityLabel="Cargando actividad" style={styles.list}>
        <Skeleton width="100%" height={space[12] + space[6]} radius="lg" />
        <Skeleton width="100%" height={space[12] + space[6]} radius="lg" />
      </View>
    );
  }
  if (failedWithoutData(state) || !state.data) {
    return (
      <ErrorState
        message="No hemos podido cargar tu actividad."
        onRetry={() => void state.refetch()}
      />
    );
  }
  if (state.data.length === 0) {
    return (
      <EmptyState
        icon={Bell}
        title="Todo tranquilo por aquí"
        message="Aquí verás solicitudes, quién te adelanta y quién bate tu récord."
      />
    );
  }
  const now = new Date();
  return (
    <View style={styles.list}>
      {state.data.map((item) => (
        <ActivityRow key={item.id} item={item} now={now} onPress={() => onOpen(item.link)} />
      ))}
      {state.hasNextPage ? (
        state.isFetchingNextPage ? (
          <ActivityIndicator color={colors.primary} />
        ) : (
          <Button label="Ver más" variant="ghost" onPress={() => void state.fetchNextPage()} />
        )
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[4] },
  list: { gap: space[2] },
});
