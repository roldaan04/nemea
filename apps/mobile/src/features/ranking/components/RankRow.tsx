import { StyleSheet, View } from 'react-native';

import { AppText, Avatar } from '@/shared/components';
import { borderWidth, colors, radius, sizes, space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import { entryAccessibilityLabel, pointsLabel } from '../format';
import type { RankingEntry } from '../types';

export type RankRowProps = { entry: RankingEntry; testID?: string };

/** Fila de ranking: posición · avatar · nombre · puntos. La del usuario va resaltada. */
export function RankRow({ entry, testID }: RankRowProps) {
  return (
    <View
      testID={testID}
      accessible
      accessibilityLabel={entryAccessibilityLabel(entry)}
      style={[styles.row, entry.is_me && styles.me]}
    >
      <AppText variant="bodyStrong" color="textMuted" tabular style={styles.rank}>
        {formatNumber(entry.rank)}
      </AppText>
      <Avatar name={entry.display_name} size="sm" />
      <View style={styles.name}>
        <AppText variant="bodyStrong" numberOfLines={1}>
          {entry.is_me ? `${entry.display_name} (tú)` : entry.display_name}
        </AppText>
        <AppText variant="caption" color="textMuted" numberOfLines={1}>
          @{entry.username}
        </AppText>
      </View>
      <AppText variant="bodyStrong" tabular>
        {pointsLabel(entry.points)}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    minHeight: sizes.touchMin + space[3],
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[3],
    paddingHorizontal: space[4],
    paddingVertical: space[2],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  me: {
    borderWidth: borderWidth.strong,
    borderColor: colors.primary,
    backgroundColor: colors.primarySoft,
  },
  rank: { minWidth: space[8], textAlign: 'center' },
  name: { flex: 1 },
});
