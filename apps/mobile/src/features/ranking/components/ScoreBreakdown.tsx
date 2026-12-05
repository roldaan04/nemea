import { Pressable, StyleSheet, View } from 'react-native';

import { formatResult } from '@/features/participations/format';
import { AppIcon, AppText } from '@/shared/components';
import { borderWidth, colors, interaction, radius, space } from '@/shared/theme';
import { pluralize } from '@/shared/util/format';

import { pointsGainLabel, standingLabel, weekLabel } from '../format';
import type { ScoreItem } from '../types';

export type ScoreBreakdownProps = {
  items: ScoreItem[];
  /** Semana de Liga en curso («AAAA-MM-DD»), para decir «Esta semana». */
  currentWeek: string;
  emptyText: string;
  /** Abre el reto: ver qué marca hay que batir y jugarlo. */
  onOpenChallenge: (challengeId: string) => void;
};

/**
 * De dónde salen los puntos del mes (ADR 0011): una fila por reto de Liga puntuado, con la mejor
 * marca validada, el puesto en ese reto y semana y los puntos que aporta. Suman el total (R18).
 */
export function ScoreBreakdown({
  items,
  currentWeek,
  emptyText,
  onOpenChallenge,
}: ScoreBreakdownProps) {
  if (items.length === 0) {
    return <AppText color="textMuted">{emptyText}</AppText>;
  }
  return (
    <View style={styles.list}>
      {items.map((item) => {
        const mark = formatResult(
          item.best_result,
          item.challenge.metric_kind,
          item.challenge.unit_label,
        );
        const week = weekLabel(item.league_week_start, item.league_week_start === currentWeek);
        const standing = standingLabel(item.rank, item.field_size);
        return (
          <Pressable
            key={`${item.challenge.id}:${item.league_week_start}`}
            accessibilityRole="button"
            accessibilityLabel={`${item.challenge.title}, ${week}: ${mark}, ${standing}, ${pluralize(item.points, 'punto', 'puntos')}`}
            accessibilityHint="Abre el reto"
            onPress={() => onOpenChallenge(item.challenge.id)}
            style={({ pressed }) => [styles.row, pressed && styles.pressed]}
          >
            <AppIcon name="trophy" variant="reward" container="ranking" />
            <View style={styles.text}>
              <AppText variant="bodyStrong" numberOfLines={1}>
                {item.challenge.title}
              </AppText>
              <AppText variant="label" color="textMuted" numberOfLines={1}>
                {`${week} · ${standing}`}
              </AppText>
            </View>
            <View style={styles.values}>
              <AppText variant="bodyStrong" tabular numberOfLines={1}>
                {mark}
              </AppText>
              <AppText variant="label" color="ranking" tabular>
                {pointsGainLabel(item.points)}
              </AppText>
            </View>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[2] },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[3],
    padding: space[3],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  pressed: { opacity: interaction.pressedOpacity },
  text: { flex: 1, gap: space[1] },
  values: { alignItems: 'flex-end', gap: space[1] },
});
