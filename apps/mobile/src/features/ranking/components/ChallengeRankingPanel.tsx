import { useState } from 'react';
import { FlatList, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { useChallengeCatalog } from '@/features/challenges/api';
import { formatResult } from '@/features/participations/format';
import { failedWithoutData } from '@/shared/api/queryState';
import { AppIcon, AppText, EmptyState, ErrorState, Skeleton } from '@/shared/components';
import { borderWidth, colors, interaction, radius, sizes, space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

import { useChallengeRanking } from '../api';
import { pointsGainLabel, weekLabel } from '../format';
import type { ChallengeRanking, ChallengeRankingEntry } from '../types';
import { RankRowLayout } from './RankRow';

const SKELETON_ROWS = 4;

export type ChallengeRankingPanelProps = {
  onOpenPlayer: (username: string) => void;
  onBrowseChallenges: () => void;
  /** Reto con el que abrir (p. ej. desde «Líderes de la semana»); si no, el primero. */
  initialChallengeId?: string | null;
};

/**
 * «Por reto» (ADR 0011): eliges un reto de Liga y ves su clasificación de la semana, con la mejor
 * marca validada de cada jugador y los puntos que le da. Es el mismo grupo que reparte los puntos
 * (R21): así se sabe qué marca hay que batir.
 */
export function ChallengeRankingPanel({
  onOpenPlayer,
  onBrowseChallenges,
  initialChallengeId = null,
}: ChallengeRankingPanelProps) {
  const catalog = useChallengeCatalog('league');
  const challenges = catalog.data ?? [];
  const [picked, setPicked] = useState<string | null>(null);
  const [week, setWeek] = useState<string | null>(null);
  const initial = challenges.some((c) => c.id === initialChallengeId) ? initialChallengeId : null;
  const selectedId = picked ?? initial ?? challenges[0]?.id ?? null;
  const ranking = useChallengeRanking(selectedId, week);

  if (failedWithoutData(catalog)) {
    return (
      <ErrorState
        message="No hemos podido cargar los retos."
        onRetry={() => void catalog.refetch()}
      />
    );
  }
  if (!catalog.data) return <LoadingRows />;
  if (challenges.length === 0) {
    return (
      <EmptyState
        icon="challenges"
        title="Aún no hay retos de Liga"
        message="Cuando haya retos de Liga, aquí verás quién va primero en cada uno."
        action={{ label: 'Ver retos', onPress: onBrowseChallenges }}
      />
    );
  }

  const pick = (id: string) => {
    setPicked(id);
    setWeek(null);
  };
  const header = (
    <View style={styles.header}>
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.picker}
        accessibilityRole="tablist"
        accessibilityLabel="Reto"
      >
        {challenges.map((challenge) => {
          const selected = challenge.id === selectedId;
          return (
            <Pressable
              key={challenge.id}
              accessibilityRole="tab"
              accessibilityState={{ selected }}
              accessibilityLabel={challenge.title}
              onPress={() => pick(challenge.id)}
              style={[styles.pill, selected ? styles.pillSelected : styles.pillIdle]}
            >
              <AppText
                variant="label"
                color={selected ? 'onPrimary' : 'textMuted'}
                maxFontSizeMultiplier={1.3}
                numberOfLines={1}
              >
                {challenge.title}
              </AppText>
            </Pressable>
          );
        })}
      </ScrollView>
      {ranking.data ? <WeekSwitcher ranking={ranking.data} onChange={setWeek} /> : null}
    </View>
  );

  if (failedWithoutData(ranking)) {
    return (
      <View style={styles.flex}>
        {header}
        <ErrorState
          message="No hemos podido cargar la clasificación."
          onRetry={() => void ranking.refetch()}
        />
      </View>
    );
  }
  if (!ranking.data) {
    return (
      <View style={styles.flex}>
        {header}
        <LoadingRows />
      </View>
    );
  }

  const data = ranking.data;
  const meOutsideList = data.me && !data.entries.some((entry) => entry.is_me) ? data.me : null;
  return (
    <View style={styles.flex}>
      <FlatList<ChallengeRankingEntry>
        testID="challenge-ranking-list"
        data={data.entries}
        keyExtractor={(entry) => entry.username}
        renderItem={({ item }) => (
          <ChallengeRankRow entry={item} ranking={data} onPress={onOpenPlayer} />
        )}
        ListHeaderComponent={header}
        ListEmptyComponent={
          <EmptyState
            icon="trophy"
            title={data.is_current_week ? 'Nadie ha marcado todavía' : 'Esa semana no puntuó nadie'}
            message={
              data.is_current_week
                ? 'La primera marca validada de la semana se pone en cabeza. ¿Vas tú?'
                : 'Prueba con otra semana o con otro reto.'
            }
          />
        }
        ItemSeparatorComponent={Separator}
        contentContainerStyle={styles.listContent}
      />
      {meOutsideList ? (
        <View style={styles.sticky}>
          <ChallengeRankRow
            entry={meOutsideList}
            ranking={data}
            onPress={onOpenPlayer}
            testID="my-challenge-rank-row"
          />
        </View>
      ) : null}
    </View>
  );
}

function ChallengeRankRow({
  entry,
  ranking,
  onPress,
  testID,
}: {
  entry: ChallengeRankingEntry;
  ranking: ChallengeRanking;
  onPress: (username: string) => void;
  testID?: string;
}) {
  const { metric_kind: metric, unit_label: unit } = ranking.challenge;
  const mark = formatResult(entry.best_result, metric, unit);
  const who = entry.is_me ? 'Tú' : entry.display_name;
  const points = entry.points === null ? '' : `, ${pluralize(entry.points, 'punto', 'puntos')}`;
  return (
    <RankRowLayout
      rank={entry.rank}
      displayName={entry.display_name}
      username={entry.username}
      isMe={entry.is_me}
      value={mark}
      detail={entry.points === null ? undefined : pointsGainLabel(entry.points)}
      accessibilityLabel={`Posición ${formatNumber(entry.rank)}, ${who}, ${mark}${points}`}
      onPress={() => onPress(entry.username)}
      testID={testID}
    />
  );
}

function WeekSwitcher({
  ranking,
  onChange,
}: {
  ranking: ChallengeRanking;
  onChange: (week: string | null) => void;
}) {
  const label = weekLabel(ranking.week_start, ranking.is_current_week);
  const players = pluralize(ranking.total_players, 'jugador', 'jugadores');
  const next = ranking.next_week;
  return (
    <View style={styles.week}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Semana anterior"
        hitSlop={space[2]}
        onPress={() => onChange(ranking.previous_week)}
        style={styles.arrow}
      >
        <AppIcon name="back" color="primary" />
      </Pressable>
      <View style={styles.weekText} accessible accessibilityLabel={`${label}, ${players}`}>
        <AppText variant="bodyStrong">{label}</AppText>
        <AppText variant="caption" color="textMuted" numberOfLines={1}>
          {`${ranking.challenge.title} · ${players}`}
        </AppText>
      </View>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Semana siguiente"
        accessibilityState={{ disabled: next === null }}
        disabled={next === null}
        hitSlop={space[2]}
        onPress={() => onChange(next)}
        style={[styles.arrow, next === null && styles.disabled]}
      >
        <AppIcon name="forward" color="primary" />
      </Pressable>
    </View>
  );
}

function LoadingRows() {
  return (
    <View accessibilityLabel="Cargando clasificación" style={styles.loading}>
      {Array.from({ length: SKELETON_ROWS }, (_, index) => (
        <Skeleton key={index} width="100%" height={space[12] + space[2]} radius="lg" />
      ))}
    </View>
  );
}

function Separator() {
  return <View style={styles.separator} />;
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  header: { gap: space[3], paddingBottom: space[3] },
  picker: { gap: space[2] },
  pill: {
    minHeight: sizes.segmentHeight,
    paddingHorizontal: space[4],
    borderRadius: radius.full,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pillSelected: { backgroundColor: colors.primary },
  pillIdle: {
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  week: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[2],
    padding: space[2],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  weekText: { flex: 1, alignItems: 'center' },
  arrow: {
    width: sizes.touchMin,
    height: sizes.touchMin,
    alignItems: 'center',
    justifyContent: 'center',
  },
  disabled: { opacity: interaction.disabledOpacity },
  loading: { gap: space[2] },
  listContent: { paddingBottom: space[6] },
  separator: { height: space[2] },
  sticky: { paddingTop: space[2], paddingBottom: space[3], backgroundColor: colors.bg },
});
