import { useRouter } from 'expo-router';
import type { ReactNode } from 'react';
import { ArrowLeft, Coins, Gem, Star, Trophy } from 'lucide-react-native';
import { ActivityIndicator, FlatList, Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { failedWithoutData } from '@/shared/api/queryState';
import { AppText, ErrorState, Skeleton, StatTile } from '@/shared/components';
import { colors, iconSize, radius, screenPadding, sizes, space, typography } from '@/shared/theme';
import { formatWeekday } from '@/shared/util/date';
import { formatNumber, pluralize } from '@/shared/util/format';

import { useMovements, useWallet } from '../api';
import { LevelProgress } from '../components/LevelProgress';
import { MovementRow } from '../components/MovementRow';
import type { Wallet } from '../types';

/**
 * Monedero: saldos, nivel, bonus de Liga de la semana y movimientos legibles (pantallas.md).
 * Todo lo calcula el backend; aquí solo se muestra.
 */
export function WalletScreen() {
  const router = useRouter();
  const wallet = useWallet();
  const movements = useMovements();
  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/'));

  const back = (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Volver"
      onPress={goBack}
      style={styles.back}
    >
      <ArrowLeft size={iconSize.lg} color={colors.text} />
    </Pressable>
  );

  if (wallet.isPending) {
    return (
      <SafeAreaView edges={['top']} style={styles.screen}>
        <View
          style={styles.content}
          accessible
          accessibilityRole="progressbar"
          accessibilityLabel="Cargando tu monedero"
        >
          {back}
          <Skeleton width="50%" height={typography.h1.lineHeight} />
          <Skeleton width="100%" height={sizes.cardThumb} radius="lg" />
          <Skeleton width="100%" height={sizes.cardThumb} radius="lg" />
        </View>
      </SafeAreaView>
    );
  }
  if (failedWithoutData(wallet) || !wallet.data) {
    return (
      <SafeAreaView edges={['top']} style={styles.screen}>
        <View style={styles.content}>{back}</View>
        <ErrorState
          message="No hemos podido cargar tu monedero. Comprueba tu conexión y vuelve a intentarlo."
          onRetry={() => void wallet.refetch()}
        />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={['top']} style={styles.screen}>
      <FlatList
        testID="wallet-movements"
        data={movements.data ?? []}
        keyExtractor={(movement) => movement.id}
        renderItem={({ item }) => <MovementRow movement={item} />}
        contentContainerStyle={styles.content}
        refreshing={wallet.isRefetching}
        onRefresh={() => {
          void wallet.refetch();
          void movements.refetch();
        }}
        ListHeaderComponent={<WalletSummary wallet={wallet.data} back={back} />}
        ListEmptyComponent={
          movements.isPending ? (
            <ActivityIndicator color={colors.primary} accessibilityLabel="Cargando movimientos" />
          ) : failedWithoutData(movements) ? (
            <ErrorState
              message="No hemos podido cargar tus movimientos."
              onRetry={() => void movements.refetch()}
            />
          ) : (
            <AppText color="textMuted">Aún no tienes movimientos.</AppText>
          )
        }
        onEndReached={() => {
          if (movements.hasNextPage && !movements.isFetchingNextPage)
            void movements.fetchNextPage();
        }}
        onEndReachedThreshold={0.5}
        ListFooterComponent={
          movements.isFetchingNextPage ? (
            <ActivityIndicator
              color={colors.primary}
              accessibilityLabel="Cargando más movimientos"
            />
          ) : undefined
        }
      />
    </SafeAreaView>
  );
}

function WalletSummary({ wallet, back }: { wallet: Wallet; back: ReactNode }) {
  return (
    <View style={styles.summary}>
      {back}
      <AppText variant="h1" accessibilityRole="header">
        Monedero
      </AppText>
      <View style={styles.tiles}>
        <StatTile
          icon={Coins}
          iconColor="coins"
          value={formatNumber(wallet.coins)}
          label="Monedas"
          accessibilityLabel={pluralize(wallet.coins, 'moneda', 'monedas')}
        />
        <StatTile
          icon={Gem}
          iconColor="diamonds"
          value={formatNumber(wallet.diamonds)}
          label="Diamantes"
          accessibilityLabel={pluralize(wallet.diamonds, 'diamante', 'diamantes')}
        />
        <StatTile
          icon={Star}
          iconColor="xp"
          value={formatNumber(wallet.level)}
          label="Nivel"
          accessibilityLabel={`Nivel ${wallet.level}`}
        />
      </View>
      <LevelProgress wallet={wallet} />
      <View
        style={styles.bonus}
        accessible
        accessibilityRole="text"
        accessibilityLabel={
          `Bonus de Liga: te quedan ${wallet.league_bonus_remaining} de ${wallet.league_bonus_total} ` +
          `monedas esta semana. Se renueva el ${formatWeekday(wallet.league_bonus_resets_at)}.`
        }
      >
        <View style={styles.bonusHeader}>
          <Trophy size={iconSize.md} color={colors.ranking} />
          <AppText variant="h3">Bonus de Liga</AppText>
          <AppText variant="bodyStrong" color="coins" tabular style={styles.right}>
            {formatNumber(wallet.league_bonus_remaining)} /{' '}
            {formatNumber(wallet.league_bonus_total)}
          </AppText>
        </View>
        <AppText variant="label" color="textMuted">
          Paga tus entradas de Liga sin tocar tus monedas. Lo que sobre caduca y se renueva el{' '}
          {formatWeekday(wallet.league_bonus_resets_at)}.
        </AppText>
      </View>
      <AppText variant="h3" accessibilityRole="header">
        Movimientos
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  content: { padding: screenPadding, gap: space[1] },
  summary: { gap: space[4], paddingBottom: space[2] },
  back: {
    width: sizes.touchMin,
    height: sizes.touchMin,
    borderRadius: radius.full,
    alignItems: 'center',
    justifyContent: 'center',
  },
  tiles: { flexDirection: 'row', gap: space[2] },
  bonus: {
    gap: space[2],
    padding: space[4],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
  },
  bonusHeader: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  right: { marginLeft: 'auto' },
});
