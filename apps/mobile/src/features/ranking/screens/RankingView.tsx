import type { ReactNode } from 'react';
import { FlatList, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';

import {
  EmptyState,
  ErrorState,
  Screen,
  SectionHeader,
  SegmentedTabs,
  Skeleton,
} from '@/shared/components';
import { colors, radius, space } from '@/shared/theme';

import { MySeasonCard, type LeagueSlots } from '../components/MySeasonCard';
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
  /** Abre el perfil de un jugador (ADR 0011). */
  onOpenPlayer: (username: string) => void;
  refresh: { refreshing: boolean; onRefresh: () => void };
  /** Contenido de «Por reto» (con sus propias consultas); `state` no se usa en esa pestaña. */
  challengePanel?: ReactNode;
  /** Huecos de Liga de la semana para «Tu temporada» (Mensual); nulo mientras cargan. */
  leagueSlots?: LeagueSlots | null;
  /** «Líderes de la semana» bajo el podio (Mensual), con su propia consulta. */
  weekLeaders?: ReactNode;
};

const TABS = [
  { key: 'monthly', label: 'Mensual' },
  { key: 'allTime', label: 'Histórico' },
  { key: 'friends', label: 'Amigos' },
  { key: 'byChallenge', label: 'Por reto' },
] as const;

const PODIUM_SIZE = 3;
const SKELETON_ROWS = 5;

/**
 * Ranking mensual, histórico, de amigos y por reto (pantallas.md §6). Vista pura: el contenedor
 * aporta los datos. Cada fila abre el perfil del jugador (de dónde salen sus puntos).
 */
export function RankingView({
  tab,
  onChangeTab,
  state,
  now,
  onRetry,
  onBrowseChallenges,
  onInviteFriends,
  onOpenPlayer,
  refresh,
  challengePanel,
  leagueSlots = null,
  weekLeaders,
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
        {tab === 'byChallenge' ? (
          challengePanel
        ) : (
          <Content
            tab={tab}
            state={state}
            now={now}
            onRetry={onRetry}
            onBrowseChallenges={onBrowseChallenges}
            onInviteFriends={onInviteFriends}
            onOpenPlayer={onOpenPlayer}
            refresh={refresh}
            leagueSlots={leagueSlots}
            weekLeaders={weekLeaders}
          />
        )}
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
  onOpenPlayer,
  refresh,
  leagueSlots = null,
  weekLeaders,
}: Omit<RankingViewProps, 'onChangeTab' | 'challengePanel'>) {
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
  // Mensual (ADR 0011): bajo el podio, tu temporada y los líderes de cada reto de la semana.
  const extras =
    tab === 'monthly' ? (
      <>
        <MySeasonCard
          me={ranking.me}
          ahead={ranking.ahead ?? null}
          totalPlayers={ranking.total_players}
          slots={leagueSlots}
          onPlayLeague={onBrowseChallenges}
          onOpenPlayer={onOpenPlayer}
        />
        {weekLeaders}
      </>
    ) : null;
  // Amigos (Fase 7): solo estás tú → invitar es lo único útil.
  if (tab === 'friends' && ranking.total_players <= 1) {
    return (
      <>
        {header}
        <EmptyState
          icon="friends"
          title="Compite con los tuyos"
          message="Añade amigos y verás aquí quién va por delante este mes, con los mismos puntos de Liga."
          action={{ label: 'Invitar amigos', onPress: onInviteFriends }}
        />
      </>
    );
  }
  if (ranking.entries.length === 0) {
    return (
      <ScrollView contentContainerStyle={styles.scrollContent}>
        {header}
        <EmptyState
          icon="trophy"
          title={
            tab === 'monthly' ? 'La temporada acaba de empezar' : 'El ranking está por estrenar'
          }
          message="Tus retos de Liga cuentan desde ya: cuando te validen un intento, sumarás puntos."
          action={{ label: 'Ver retos', onPress: onBrowseChallenges }}
        />
        {extras}
      </ScrollView>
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
        renderItem={({ item }) => <RankRow entry={item} onPress={onOpenPlayer} />}
        ListHeaderComponent={
          <View style={styles.headerBlock}>
            {header}
            <Podium entries={ranking.entries.slice(0, PODIUM_SIZE)} onPressEntry={onOpenPlayer} />
            {extras}
            {extras && rest.length > 0 ? <SectionHeader title="Clasificación" /> : null}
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
          <RankRow entry={meOutsideList} onPress={onOpenPlayer} testID="my-rank-row" />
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
  headerBlock: { gap: space[4], paddingBottom: space[2] },
  scrollContent: { gap: space[4], paddingBottom: space[6] },
  separator: { height: space[2] },
  sticky: {
    paddingTop: space[2],
    paddingBottom: space[3],
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    backgroundColor: colors.bg,
  },
});
