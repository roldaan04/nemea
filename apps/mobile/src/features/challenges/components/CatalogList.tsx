import { ListFilter, Target } from 'lucide-react-native';
import { ActivityIndicator, FlatList, RefreshControl, StyleSheet, View } from 'react-native';

import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import { AppText, Button, EmptyState, ErrorState, Skeleton } from '@/shared/components';
import { colors, radius, sizes, space } from '@/shared/theme';

import { INVALID_CURSOR, type useChallengeCatalog } from '../api';
import type { CatalogFilter } from '../types';
import { ChallengeCard } from './ChallengeCard';

const EMPTY_COPY: Record<CatalogFilter, { title: string; message: string }> = {
  all: {
    title: 'Los retos están en camino',
    message: 'Muy pronto podrás elegir tu reto, medirte y subir en el ranking.',
  },
  league: {
    title: 'Aún no hay retos de Liga',
    message: 'Estamos preparando retos que puntúan para el ranking. Vuelve pronto.',
  },
  soloFree: {
    title: 'Aún no hay retos solo libres',
    message: 'Mientras tanto, prueba los retos de Liga: también puedes jugarlos en modo Libre.',
  },
};

const SKELETON_KEYS = ['a', 'b', 'c', 'd'];

export type CatalogListProps = {
  filter: CatalogFilter;
  catalog: ReturnType<typeof useChallengeCatalog>;
  onOpenChallenge: (id: string) => void;
  /** Reinicia el listado desde la primera página (cursor ya no válido). */
  onRestart: () => void;
};

/**
 * Lista virtualizada y paginada del catálogo con sus estados: carga, error, vacío, cargando
 * más, error al cargar más y «tira para actualizar».
 */
export function CatalogList({ filter, catalog, onOpenChallenge, onRestart }: CatalogListProps) {
  if (catalog.isPending) return <CatalogSkeleton />;

  // En v5, un fallo al cargar más páginas o al refrescar también marca `isError`, pero conserva
  // los datos: solo se sustituye la lista si no hay nada que mostrar (auditoría M5).
  if (failedWithoutData(catalog)) {
    return (
      <ErrorState
        message="No hemos podido cargar los retos. Comprueba tu conexión y vuelve a intentarlo."
        onRetry={() => void catalog.refetch()}
      />
    );
  }

  const items = catalog.data ?? [];
  if (items.length === 0) {
    return <EmptyState icon={filter === 'all' ? Target : ListFilter} {...EMPTY_COPY[filter]} />;
  }

  const loadMore = () => {
    if (catalog.hasNextPage && !catalog.isFetchingNextPage && !catalog.isFetchNextPageError) {
      void catalog.fetchNextPage();
    }
  };
  const retryMore = isApiError(catalog.error, INVALID_CURSOR)
    ? onRestart
    : () => void catalog.fetchNextPage();

  return (
    <FlatList
      testID="catalog-list"
      data={items}
      keyExtractor={(challenge) => challenge.id}
      renderItem={({ item }) => (
        <ChallengeCard challenge={item} onPress={() => onOpenChallenge(item.id)} />
      )}
      contentContainerStyle={styles.list}
      ListHeaderComponent={
        catalog.isRefetchError ? (
          <View style={styles.refreshError} accessibilityLiveRegion="polite">
            <AppText color="textMuted">No hemos podido actualizar los retos.</AppText>
            <Button
              label="Reintentar"
              variant="secondary"
              size="md"
              onPress={() => void catalog.refetch()}
            />
          </View>
        ) : undefined
      }
      onEndReached={loadMore}
      onEndReachedThreshold={0.5}
      refreshControl={
        <RefreshControl
          refreshing={catalog.isRefetching && !catalog.isFetchingNextPage}
          onRefresh={() => void catalog.refetch()}
          tintColor={colors.primary}
          colors={[colors.primary]}
          progressBackgroundColor={colors.surface}
        />
      }
      ListFooterComponent={
        <CatalogFooter
          loading={catalog.isFetchingNextPage}
          failed={catalog.isFetchNextPageError}
          onRetry={retryMore}
        />
      }
    />
  );
}

function CatalogFooter({
  loading,
  failed,
  onRetry,
}: {
  loading: boolean;
  failed: boolean;
  onRetry: () => void;
}) {
  if (loading) {
    return (
      <ActivityIndicator
        style={styles.footer}
        color={colors.primary}
        accessibilityLabel="Cargando más retos"
      />
    );
  }
  if (!failed) return null;
  return (
    <View style={[styles.footer, styles.footerError]} accessibilityLiveRegion="polite">
      <AppText color="textMuted">No hemos podido cargar más retos.</AppText>
      <Button label="Reintentar" variant="secondary" size="md" onPress={onRetry} />
    </View>
  );
}

function CatalogSkeleton() {
  return (
    <View
      style={styles.list}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel="Cargando retos"
    >
      {SKELETON_KEYS.map((key) => (
        <Skeleton key={key} width="100%" height={sizes.cardThumb} radius="lg" />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[3], paddingBottom: space[6] },
  footer: { paddingVertical: space[4] },
  footerError: { alignItems: 'center', gap: space[2], borderRadius: radius.lg },
  refreshError: { alignItems: 'center', gap: space[2], paddingVertical: space[2] },
});
