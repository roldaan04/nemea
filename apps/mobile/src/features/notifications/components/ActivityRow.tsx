import { Pressable, StyleSheet, View } from 'react-native';

import { AppIcon, AppText, type IconTint } from '@/shared/components';
import type { IconName } from '@/shared/icons/registry';
import { borderWidth, colors, interaction, radius, space } from '@/shared/theme';
import { formatTimeAgo } from '@/shared/util/date';

import type { ActivityItem } from '../types';

/** Icono y color por tipo; un tipo desconocido (la API puede crecer) usa el genérico. */
const KIND_ICON: Record<string, { icon: IconName; color: IconTint }> = {
  friend_request: { icon: 'addFriend', color: 'primary' },
  friend_accepted: { icon: 'addFriend', color: 'primary' },
  group_joined: { icon: 'group', color: 'primary' },
  group_invite: { icon: 'addFriend', color: 'primary' },
  overtaken: { icon: 'crown', color: 'ranking' },
  record_beaten: { icon: 'medal', color: 'ranking' },
};
const FALLBACK: { icon: IconName; color: IconTint } = { icon: 'group', color: 'primary' };

export type ActivityRowProps = { item: ActivityItem; now: Date; onPress: () => void };

export function ActivityRow({ item, now, onPress }: ActivityRowProps) {
  const { icon, color } = KIND_ICON[item.kind] ?? FALLBACK;
  const when = formatTimeAgo(item.created_at, now);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${item.read ? '' : 'Nuevo. '}${item.title}. ${item.body} ${when}`}
      onPress={onPress}
      style={({ pressed }) => [styles.row, !item.read && styles.unread, pressed && styles.pressed]}
    >
      <AppIcon name={icon} variant="reward" container={color} />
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
