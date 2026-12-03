import { Crown, Medal, UserPlus, UsersRound, type LucideIcon } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';

import { AppText, type TextColor } from '@/shared/components';
import { borderWidth, colors, iconSize, interaction, radius, space } from '@/shared/theme';
import { formatTimeAgo } from '@/shared/util/date';

import type { ActivityItem } from '../types';

/** Icono y color por tipo; un tipo desconocido (la API puede crecer) usa el genérico. */
const KIND_ICON: Record<string, { icon: LucideIcon; color: TextColor }> = {
  friend_request: { icon: UserPlus, color: 'primary' },
  friend_accepted: { icon: UserPlus, color: 'primary' },
  group_joined: { icon: UsersRound, color: 'primary' },
  group_invite: { icon: UserPlus, color: 'primary' },
  overtaken: { icon: Crown, color: 'ranking' },
  record_beaten: { icon: Medal, color: 'ranking' },
};
const FALLBACK = { icon: UsersRound, color: 'primary' as TextColor };

export type ActivityRowProps = { item: ActivityItem; now: Date; onPress: () => void };

export function ActivityRow({ item, now, onPress }: ActivityRowProps) {
  const { icon: Icon, color } = KIND_ICON[item.kind] ?? FALLBACK;
  const when = formatTimeAgo(item.created_at, now);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${item.read ? '' : 'Nuevo. '}${item.title}. ${item.body} ${when}`}
      onPress={onPress}
      style={({ pressed }) => [styles.row, !item.read && styles.unread, pressed && styles.pressed]}
    >
      <Icon size={iconSize.lg} color={colors[color]} />
      <View style={styles.text}>
        <AppText variant="bodyStrong">{item.title}</AppText>
        <AppText color="textMuted">{item.body}</AppText>
        <AppText variant="caption" color="textMuted">
          {when}
        </AppText>
      </View>
      {!item.read ? <View style={styles.dot} /> : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: space[3],
    padding: space[4],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  unread: { borderColor: colors.primary },
  pressed: { opacity: interaction.pressedOpacity },
  text: { flex: 1, gap: space[1] },
  dot: {
    width: space[2],
    height: space[2],
    borderRadius: radius.full,
    backgroundColor: colors.primary,
    marginTop: space[2],
  },
});
