import { StyleSheet, View } from 'react-native';

import { AppIcon, AppText, RewardIcon } from '@/shared/components';
import { borderWidth, colors, interaction, radius, space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import type { Achievement } from '../types';

/** Logros: desbloqueados en color `xp`; bloqueados en gris con candado (R25). */
export function AchievementsGrid({ achievements }: { achievements: Achievement[] }) {
  const unlocked = achievements.filter((item) => item.unlocked_at !== null).length;
  return (
    <View style={styles.wrap}>
      <AppText variant="label" color="textMuted">
        {formatNumber(unlocked)} de {formatNumber(achievements.length)} desbloqueados
      </AppText>
      <View style={styles.grid}>
        {achievements.map((item) => (
          <AchievementTile key={item.key} achievement={item} />
        ))}
      </View>
    </View>
  );
}

function AchievementTile({ achievement }: { achievement: Achievement }) {
  const locked = achievement.unlocked_at === null;
  return (
    <View
      style={[styles.tile, locked && styles.locked]}
      accessible
      accessibilityRole="text"
      accessibilityLabel={`${achievement.title}, ${locked ? 'bloqueado' : 'desbloqueado'}. ${achievement.description}`}
    >
      {locked ? (
        <AppIcon name="locked" color="secondary" container="neutral" />
      ) : (
        <RewardIcon kind="achievement" size="md" />
      )}
      <AppText variant="label" numberOfLines={2} style={styles.center}>
        {achievement.title}
      </AppText>
      <AppText variant="caption" color="textMuted" numberOfLines={3} style={styles.center}>
        {achievement.description}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: space[2] },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space[2] },
  tile: {
    width: '48%',
    flexGrow: 1,
    alignItems: 'center',
    gap: space[1],
    padding: space[3],
    borderRadius: radius.lg,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  locked: { opacity: interaction.pressedOpacity },
  center: { textAlign: 'center' },
});
