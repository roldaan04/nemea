import { Target } from 'lucide-react-native';
import { ActivityIndicator, FlatList, StyleSheet, View } from 'react-native';

import { failedWithoutData } from '@/shared/api/queryState';
import { EmptyState, ErrorState, Skeleton } from '@/shared/components';
import { colors, sizes, space } from '@/shared/theme';

import { useMyParticipations } from '../api';
import type { Participation } from '../types';
import { ParticipationCard } from './ParticipationCard';

const SKELETON_KEYS = ['a', 'b', 'c'];

export type MyParticipationsListProps = {
  onOpenParticipation: (participation: Participation) => void;
  onBrowseChallenges: () => void;
};

/** «Mis retos»: participaciones propias, las más recientes primero, paginadas por cursor. */
export function MyParticipationsList({
  onOpenParticipation,
  onBrowseChallenges,
}: MyParticipationsListProps) {
  const mine = useMyParticipations();

  if (mine.isPending) {
    return (
      <View
        style={styles.list}
        accessible
        accessibilityRole="progressbar"
        accessibilityLabel="Cargando tus retos"
      >
        {SKELETON_KEYS.map((key) => (
          <Skeleton key={key} width="100%" height={sizes.cardThumb} radius="lg" />
        ))}
      </View>
    );
  }
  if (failedWithoutData(mine)) {
    return (
      <ErrorState
        message="No hemos podido cargar tus retos. Comprueba tu conexión y vuelve a intentarlo."
        onRetry={() => void mine.refetch()}
      />
    );
  }

  const items = mine.data ?? [];
  if (items.length === 0) {
    return (
      <EmptyState
        icon={Target}
        title="Aún no has hecho ningún reto"
        message="Elige uno y empieza a medir."
        action={{ label: 'Ver todos los retos', onPress: onBrowseChallenges }}
      />
    );
  }

  return (
    <FlatList
      testID="my-participations"
      data={items}
      keyExtractor={(participation) => participation.id}
      renderItem={({ item }) => (
        <ParticipationCard participation={item} onOpen={onOpenParticipation} />
      )}
      contentContainerStyle={styles.list}
      onEndReached={() => {
        if (mine.hasNextPage && !mine.isFetchingNextPage) void mine.fetchNextPage();
      }}
      onEndReachedThreshold={0.5}
      ListFooterComponent={
        mine.isFetchingNextPage ? (
          <ActivityIndicator
            color={colors.primary}
            accessibilityLabel="Cargando más retos"
            style={styles.footer}
          />
        ) : undefined
      }
    />
  );
}

const styles = StyleSheet.create({
  list: { gap: space[3], paddingBottom: space[6] },
  footer: { paddingVertical: space[4] },
});
