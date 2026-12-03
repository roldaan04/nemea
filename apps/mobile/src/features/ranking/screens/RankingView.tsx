import { Trophy, Users } from 'lucide-react-native';
import { FlatList, RefreshControl, StyleSheet, View } from 'react-native';

import { EmptyState, ErrorState, Screen, SegmentedTabs, Skeleton } from '@/shared/components';
import { colors, radius, space } from '@/shared/theme';

import { Podium } from '../components/Podium';
import { RankRow } from '../components/RankRow';
import { SeasonHeader } from '../components/SeasonHeader';
import type { Ranking, RankingEntry, RankingTab } from '../types';

export type RankingState =
  { status: 'loading' } | { status: 'error' } | { status: 'success'; ranking: Ranking };

export type RankingViewProps = {
  tab: RankingTab;
  onChangeTab: (tab: RankingTab) => void;
  state: RankingState;
  now: Date;
  onRetry: () => void;
  onBrowseChallenges: () => void;
  onInviteFriends: () => void;
  refresh: { refreshing: boolean; onRefresh: () => void };
};

const TABS = [
  { key: 'monthly', label: 'Mensual' },
  { key: 'allTime', label: 'Histórico' },
  { key: 'friends', label: 'Amigos' },
] as const;

const PODIUM_SIZE = 3;
const SKELETON_ROWS = 5;

/** Ranking mensual e histórico (pantallas.md §6). Vista pura: el contenedor aporta los datos. */
export function RankingView({
  tab,
  onChangeTab,
  state,
  now,
  onRetry,
  onBrowseChallenges,
  onInviteFriends,
  refresh,
}: RankingViewProps) {
  return (
    <Screen title="Ranking" scroll={false}>
      <View style={styles.body}>
        <SegmentedTabs
          options={TABS}
          selectedKey={tab}
          onChange={onChangeTab}
          accessibilityLabel="Tipo de ranking"
        />
        <Content
          tab={tab}
          state={state}
          now={now}
          onRetry={onRetry}
          onBrowseChallenges={onBrowseChallenges}
          onInviteFriends={onInviteFriends}
          refresh={refresh}
        />
      </View>
    </Screen>
  );
}

function Content({
  tab,
  state,
  now,
  onRetry,
  onBrowseChallenges,
  onInviteFriends,
  refresh,
}: Omit<RankingViewProps, 'onChangeTab'>) {
  if (state.status === 'loading') {
    return (
      <View testID="ranking-loading" accessibilityLabel="Cargando ranking" style={styles.list}>
        {Array.from({ length: SKELETON_ROWS }, (_, index) => (
          <Skeleton key={index} width="100%" height={space[12] + space[2]} radius="lg" />
        ))}
      </View>
    );
  }
  if (state.status === 'error') {
    return <ErrorState message="No hemos podido cargar el ranking." onRetry={onRetry} />;
  }

  const { ranking } = state;
  const header = ranking.season ? <SeasonHeader season={ranking.season} now={now} /> : null;
  // Amigos (Fase 7): solo estás tú → invitar es lo único útil.
  if (tab === 'friends' && ranking.total_players <= 1) {
    return (
      <>
        {header}
        <EmptyState
          icon={Users}
          title="Compite con los tuyos"
          message="Añade amigos y verás aquí quién va por delante este mes, con los mismos puntos de Liga."
          action={{ label: 'Invitar amigos', onPress: onInviteFriends }}
        />
      </>
    );
  }
  if (ranking.entries.length === 0) {
    return (
      <>
        {header}
        <EmptyState
          icon={Trophy}
          title={
            tab === 'monthly' ? 'La temporada acaba de empezar' : 'El ranking está por estrenar'
          }
          message="Tus retos de Liga cuentan desde ya: cuando te validen un intento, sumarás puntos."
          action={{ label: 'Ver retos', onPress: onBrowseChallenges }}
        />
      </>
    );
  }

  const rest = ranking.entries.slice(PODIUM_SIZE);
  const meOutsideList =
    ranking.me && !ranking.entries.some((entry) => entry.is_me) ? ranking.me : null;

  return (
    <>
      <FlatList<RankingEntry>
        testID="ranking-list"
        data={rest}
        keyExtractor={(entry) => entry.username}
        renderItem={({ item }) => <RankRow entry={item} />}
        ListHeaderComponent={
          <View style={styles.headerBlock}>
            {header}
            <Podium entries={ranking.entries.slice(0, PODIUM_SIZE)} />
          </View>
        }
        ItemSeparatorComponent={Separator}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl
            refreshing={refresh.refreshing}
            onRefresh={refresh.onRefresh}
            tintColor={colors.primary}
            colors={[colors.primary]}
            progressBackgroundColor={colors.surface}
          />
        }
      />
      {meOutsideList ? (
        <View style={styles.sticky}>
          <RankRow entry={meOutsideList} testID="my-rank-row" />
        </View>
      ) : null}
    </>
  );
}

function Separator() {
  return <View style={styles.separator} />;
}

const styles = StyleSheet.create({
  body: { flex: 1, gap: space[4] },
  list: { gap: space[2] },
  listContent: { paddingBottom: space[6] },
  headerBlock: { gap: space[2] },
  separator: { height: space[2] },
  sticky: {
    paddingTop: space[2],
    paddingBottom: space[3],
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    backgroundColor: colors.bg,
  },
});
