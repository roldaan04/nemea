import { Pressable, StyleSheet, View } from 'react-native';

import { AppIcon, AppText, Avatar } from '@/shared/components';
import { borderWidth, colors, interaction, radius, space } from '@/shared/theme';

import { entryAccessibilityLabel, pointsLabel } from '../format';
import type { RankingEntry } from '../types';

export type PodiumProps = {
  entries: RankingEntry[];
  /** Abre el perfil del jugador (ADR 0011). */
  onPressEntry?: (username: string) => void;
};

/**
 * Los tres primeros puestos (2.º · 1.º · 3.º). Con empates puede haber dos «1.º»: se muestra el
 * puesto real, no la columna.
 */
export function Podium({ entries, onPressEntry }: PodiumProps) {
  const [first, second, third] = entries;
  if (!first) return null;
  return (
    <View testID="podium" style={styles.row} accessibilityRole="summary">
      <Spot entry={second} onPress={onPressEntry} />
      <Spot entry={first} leader onPress={onPressEntry} />
      <Spot entry={third} onPress={onPressEntry} />
    </View>
  );
}

type SpotProps = {
  entry: RankingEntry | undefined;
  leader?: boolean;
  onPress?: (username: string) => void;
};

function Spot({ entry, leader = false, onPress }: SpotProps) {
  if (!entry) return <View style={styles.spot} />;
  return (
    <Pressable
      style={({ pressed }) => [styles.spot, leader && styles.leader, pressed && styles.pressed]}
      accessibilityRole={onPress ? 'button' : undefined}
      accessibilityLabel={entryAccessibilityLabel(entry)}
      accessibilityHint={onPress ? 'Abre su perfil' : undefined}
      disabled={!onPress}
      onPress={() => onPress?.(entry.username)}
    >
      <AppIcon name="crown" color="ranking" variant="status" size={leader ? 'lg' : 'md'} />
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
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', gap: space[2], paddingVertical: space[4] },
  spot: { flex: 1, alignItems: 'center', gap: space[1] },
  leader: { paddingBottom: space[4] },
  pressed: { opacity: interaction.pressedOpacity },
  ring: { borderRadius: radius.full, padding: space[1] },
  leaderRing: { borderWidth: borderWidth.strong, borderColor: colors.primary },
  meRing: { backgroundColor: colors.primarySoft },
  centered: { textAlign: 'center' },
});
