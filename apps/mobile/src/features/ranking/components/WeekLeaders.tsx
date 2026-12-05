import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { formatResult } from '@/features/participations/format';
import { failedWithoutData } from '@/shared/api/queryState';
import { AppIcon, AppText, Button, SectionHeader, Skeleton } from '@/shared/components';
import { borderWidth, colors, interaction, radius, sizes, space } from '@/shared/theme';
import { pluralize } from '@/shared/util/format';

import { useWeekLeaders } from '../api';
import { standingLabel } from '../format';
import type { ChallengeLeaders } from '../types';

const SKELETON_CARDS = 2;

/** «Ana Pérez» o «Ana Pérez y 1 más» si empatan en cabeza. */
export function leaderName(item: ChallengeLeaders): string | null {
  const [first, ...rest] = item.leaders;
  if (!first) return null;
  return rest.length === 0 ? first.display_name : `${first.display_name} y ${rest.length} más`;
}

/**
 * «Líderes de la semana» bajo el podio (ADR 0011): un carrusel con cada reto de Liga, quién va
 * primero y su marca, y dónde vas tú. Tocar uno abre su clasificación en «Por reto».
 */
export function WeekLeaders({ onOpenChallenge }: { onOpenChallenge: (id: string) => void }) {
  const leaders = useWeekLeaders();

  let body;
  if (failedWithoutData(leaders)) {
    body = (
      <View style={styles.error}>
        <AppText color="textMuted">No hemos podido cargar los líderes.</AppText>
        <Button
          label="Reintentar"
          variant="ghost"
          size="md"
          onPress={() => void leaders.refetch()}
        />
      </View>
    );
  } else if (!leaders.data) {
    body = (
      <View style={styles.row} accessibilityLabel="Cargando líderes">
        {Array.from({ length: SKELETON_CARDS }, (_, index) => (
          <Skeleton key={index} width={sizes.leaderCardWidth} height={space[12] * 2} radius="lg" />
        ))}
      </View>
    );
  } else if (leaders.data.items.length === 0) {
    return null;
  } else {
    body = (
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.row}
        testID="week-leaders"
      >
        {leaders.data.items.map((item) => (
          <LeaderCard key={item.challenge.id} item={item} onPress={onOpenChallenge} />
        ))}
      </ScrollView>
    );
  }

  return (
    <View style={styles.section}>
      <SectionHeader title="Líderes de la semana" />
      {body}
    </View>
  );
}

function LeaderCard({ item, onPress }: { item: ChallengeLeaders; onPress: (id: string) => void }) {
  const { challenge, me } = item;
  const name = leaderName(item);
  const best = item.leaders[0];
  const mark = best
    ? formatResult(best.best_result, challenge.metric_kind, challenge.unit_label)
    : null;
  const mine = me ? `Tú: ${standingLabel(me.rank, item.total_players)}` : null;
  const footer =
    mine ?? (best ? pluralize(item.total_players, 'jugador', 'jugadores') : '¿Te estrenas tú?');
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={
        name && mark
          ? `${challenge.title}: va primero ${name} con ${mark}. ${footer}`
          : `${challenge.title}: nadie ha marcado esta semana. ${footer}`
      }
      accessibilityHint="Abre la clasificación del reto"
      onPress={() => onPress(challenge.id)}
      style={({ pressed }) => [styles.card, me && styles.cardMine, pressed && styles.pressed]}
    >
      <AppText variant="bodyStrong" numberOfLines={1}>
        {challenge.title}
      </AppText>
      <View style={styles.leader}>
        <AppIcon name="crown" variant="reward" color="ranking" size="sm" />
        <AppText
          variant="label"
          color={name ? 'text' : 'textMuted'}
          numberOfLines={1}
          style={styles.flex}
        >
          {name ?? 'Nadie aún'}
        </AppText>
      </View>
      <AppText variant="h3" tabular numberOfLines={1}>
        {mark ?? '—'}
      </AppText>
      <AppText variant="label" color={mine ? 'primary' : 'textMuted'} tabular numberOfLines={1}>
        {footer}
      </AppText>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[3] },
  row: { flexDirection: 'row', gap: space[2] },
  error: { gap: space[2], alignItems: 'flex-start' },
  card: {
    width: sizes.leaderCardWidth,
    gap: space[1],
    padding: space[3],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  cardMine: { borderColor: colors.primary },
  pressed: { opacity: interaction.pressedOpacity },
  leader: { flexDirection: 'row', alignItems: 'center', gap: space[1] },
  flex: { flex: 1 },
});
