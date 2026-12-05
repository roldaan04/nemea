import { Pressable, StyleSheet, View } from 'react-native';

import { AppText, Avatar } from '@/shared/components';
import { borderWidth, colors, interaction, radius, sizes, space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import { entryAccessibilityLabel, pointsLabel } from '../format';
import type { RankingEntry } from '../types';

export type RankRowLayoutProps = {
  rank: number;
  displayName: string;
  username: string;
  isMe: boolean;
  /** Cifra principal a la derecha («340 pts», «25 flexiones»). */
  value: string;
  /** Línea secundaria a la derecha («+110 pts»). */
  detail?: string;
  accessibilityLabel: string;
  /** Abre el perfil del jugador; sin él, la fila es solo informativa. */
  onPress?: () => void;
  testID?: string;
};

/** Fila de ranking: posición · avatar · nombre · cifra. La del usuario va resaltada. */
export function RankRowLayout({
  rank,
  displayName,
  username,
  isMe,
  value,
  detail,
  accessibilityLabel,
  onPress,
  testID,
}: RankRowLayoutProps) {
  const content = (
    <>
      <AppText variant="bodyStrong" color="textMuted" tabular style={styles.rank}>
        {formatNumber(rank)}
      </AppText>
      <Avatar name={displayName} size="sm" />
      <View style={styles.name}>
        <AppText variant="bodyStrong" numberOfLines={1}>
          {isMe ? `${displayName} (tú)` : displayName}
        </AppText>
        <AppText variant="caption" color="textMuted" numberOfLines={1}>
          @{username}
        </AppText>
      </View>
      <View style={styles.value}>
        <AppText variant="bodyStrong" tabular numberOfLines={1}>
          {value}
        </AppText>
        {detail ? (
          <AppText variant="caption" color="ranking" tabular numberOfLines={1}>
            {detail}
          </AppText>
        ) : null}
      </View>
    </>
  );
  if (!onPress) {
    return (
      <View
        testID={testID}
        accessible
        accessibilityLabel={accessibilityLabel}
        style={[styles.row, isMe && styles.me]}
      >
        {content}
      </View>
    );
  }
  return (
    <Pressable
      testID={testID}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      accessibilityHint="Abre su perfil"
      onPress={onPress}
      style={({ pressed }) => [styles.row, isMe && styles.me, pressed && styles.pressed]}
    >
      {content}
    </Pressable>
  );
}

export type RankRowProps = {
  entry: RankingEntry;
  onPress?: (username: string) => void;
  testID?: string;
};

/** Fila del ranking mensual, histórico, de amigos o de grupo (puntos de Liga). */
export function RankRow({ entry, onPress, testID }: RankRowProps) {
  return (
    <RankRowLayout
      rank={entry.rank}
      displayName={entry.display_name}
      username={entry.username}
      isMe={entry.is_me}
      value={pointsLabel(entry.points)}
      accessibilityLabel={entryAccessibilityLabel(entry)}
      onPress={onPress ? () => onPress(entry.username) : undefined}
      testID={testID}
    />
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
  pressed: { opacity: interaction.pressedOpacity },
  rank: { minWidth: space[8], textAlign: 'center' },
  name: { flex: 1 },
  value: { alignItems: 'flex-end' },
});
