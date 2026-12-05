import { StyleSheet, View } from 'react-native';

import { formatResult, participationStateLabel } from '@/features/participations/format';
import { standingLabel } from '@/features/ranking/format';
import { AppText, Chip } from '@/shared/components';
import { borderWidth, colors, radius, space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

import type { InPlayItem } from '../types';

/** «Intentos 1/3 · 1 por validar · 2.º de 5». */
export function inPlaySummary(item: InPlayItem): string {
  const parts = [`Intentos ${formatNumber(item.attempts_used)}/${formatNumber(item.max_attempts)}`];
  if (item.pending_validation > 0) {
    parts.push(`${formatNumber(item.pending_validation)} por validar`);
  }
  if (item.league_rank != null && item.league_field_size != null) {
    parts.push(standingLabel(item.league_rank, item.league_field_size));
  }
  return parts.join(' · ');
}

/**
 * Lo que un jugador está jugando esta semana (ADR 0011, solo su círculo): retos de Liga de la
 * semana y Libres activos, con intentos usados, marca validada y puesto en el reto.
 */
export function InPlayList({ items, emptyText }: { items: InPlayItem[]; emptyText: string }) {
  if (items.length === 0) {
    return <AppText color="textMuted">{emptyText}</AppText>;
  }
  return (
    <View style={styles.list}>
      {items.map((item) => {
        const { challenge } = item;
        const mark =
          item.best_result === null
            ? 'Sin marca validada'
            : formatResult(item.best_result, challenge.metric_kind, challenge.unit_label);
        const summary = inPlaySummary(item);
        const left = Math.max(item.max_attempts - item.attempts_used, 0);
        const state =
          item.state === 'active'
            ? pluralize(left, 'intento por jugar', 'intentos por jugar')
            : participationStateLabel(item.state);
        return (
          <View
            key={`${challenge.id}:${item.mode}`}
            style={styles.row}
            accessible
            accessibilityRole="text"
            accessibilityLabel={`${challenge.title}, ${item.mode === 'league' ? 'Liga' : 'Libre'}. ${summary}. ${state}. Mejor marca: ${mark}`}
          >
            <View style={styles.top}>
              <AppText variant="bodyStrong" numberOfLines={1} style={styles.title}>
                {challenge.title}
              </AppText>
              <Chip kind={item.mode === 'league' ? 'league' : 'free'} />
            </View>
            <View style={styles.bottom}>
              <View style={styles.text}>
                <AppText variant="label" color="textMuted">
                  {summary}
                </AppText>
                <AppText variant="caption" color="primary">
                  {state}
                </AppText>
              </View>
              <AppText variant="h3" tabular>
                {mark}
              </AppText>
            </View>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[2] },
  row: {
    gap: space[2],
    padding: space[3],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  top: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  title: { flex: 1 },
  bottom: { flexDirection: 'row', alignItems: 'flex-end', gap: space[2] },
  text: { flex: 1, gap: space[1] },
});
