import { StyleSheet, View } from 'react-native';

import { RankRow } from '@/features/ranking/components/RankRow';
import type { Ranking } from '@/features/ranking/types';
import { EmptyState, ErrorState, Skeleton } from '@/shared/components';
import { space } from '@/shared/theme';

export type CircleRankingState =
  { status: 'loading' } | { status: 'error' } | { status: 'success'; ranking: Ranking };

/**
 * Ranking de un círculo (grupo) dentro de una pantalla con scroll: todas las filas (≤ 50) sin
 * lista virtualizada. Mismos puntos de Liga que el global (R19).
 */
export function CircleRanking({
  state,
  onRetry,
  onOpenPlayer,
}: {
  state: CircleRankingState;
  onRetry: () => void;
  /** Abre el perfil del jugador (ADR 0011). */
  onOpenPlayer?: (username: string) => void;
}) {
  if (state.status === 'loading') {
    return (
      <View accessibilityLabel="Cargando ranking" style={styles.list}>
        <Skeleton width="100%" height={space[12]} radius="lg" />
        <Skeleton width="100%" height={space[12]} radius="lg" />
      </View>
    );
  }
  if (state.status === 'error') {
    return <ErrorState message="No hemos podido cargar el ranking." onRetry={onRetry} />;
  }
  if (state.ranking.entries.every((entry) => entry.points === 0)) {
    return (
      <EmptyState
        icon="trophy"
        title="Nadie ha puntuado todavía"
        message="Los puntos de vuestros retos de Liga validados aparecerán aquí."
      />
    );
  }
  return (
    <View style={styles.list}>
      {state.ranking.entries.map((entry) => (
        <RankRow key={entry.username} entry={entry} onPress={onOpenPlayer} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[2] },
});
