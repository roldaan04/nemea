import { Crown } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText, Avatar } from '@/shared/components';
import { borderWidth, colors, iconSize, radius, space } from '@/shared/theme';

import { entryAccessibilityLabel, pointsLabel } from '../format';
import type { RankingEntry } from '../types';

export type PodiumProps = { entries: RankingEntry[] };

/**
 * Los tres primeros puestos (2.º · 1.º · 3.º). Con empates puede haber dos «1.º»: se muestra el
 * puesto real, no la columna.
 */
export function Podium({ entries }: PodiumProps) {
  const [first, second, third] = entries;
  if (!first) return null;
  return (
    <View testID="podium" style={styles.row} accessibilityRole="summary">
      <Spot entry={second} />
      <Spot entry={first} leader />
      <Spot entry={third} />
    </View>
  );
}

function Spot({ entry, leader = false }: { entry: RankingEntry | undefined; leader?: boolean }) {
  if (!entry) return <View style={styles.spot} />;
  return (
    <View
      style={[styles.spot, leader && styles.leader]}
      accessible
      accessibilityLabel={entryAccessibilityLabel(entry)}
    >
      <Crown
        size={leader ? iconSize.lg : iconSize.md}
        color={colors.ranking}
        fill={colors.ranking}
      />
      <View style={[styles.ring, leader && styles.leaderRing, entry.is_me && styles.meRing]}>
        <Avatar name={entry.display_name} size={leader ? 'lg' : 'md'} />
      </View>
      <AppText variant="label" color="ranking" tabular>
        {`${entry.rank}.º`}
      </AppText>
      <AppText variant="label" numberOfLines={1} style={styles.centered}>
        {entry.is_me ? 'Tú' : entry.display_name}
      </AppText>
      <AppText variant="bodyStrong" tabular>
        {pointsLabel(entry.points)}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', gap: space[2], paddingVertical: space[4] },
  spot: { flex: 1, alignItems: 'center', gap: space[1] },
  leader: { paddingBottom: space[4] },
  ring: { borderRadius: radius.full, padding: space[1] },
  leaderRing: { borderWidth: borderWidth.strong, borderColor: colors.primary },
  meRing: { backgroundColor: colors.primarySoft },
  centered: { textAlign: 'center' },
});
