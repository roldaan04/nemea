import { ChevronRight } from 'lucide-react-native';
import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { AppText, Avatar } from '@/shared/components';
import { borderWidth, colors, iconSize, interaction, radius, sizes, space } from '@/shared/theme';

import type { UserSummary } from '../types';

export type UserRowProps = {
  user: UserSummary;
  /** Texto bajo el nombre; por defecto, `@usuario`. */
  detail?: string;
  /**
   * Acciones a la derecha (botones). Sin acciones, `onPress` hace pulsable toda la fila (con
   * chevron); con acciones, solo la parte de avatar y nombre, para no pisar los botones.
   */
  actions?: ReactNode;
  onPress?: () => void;
  testID?: string;
};

/** Fila de persona: avatar · nombre · detalle · acciones. */
export function UserRow({ user, detail, actions, onPress, testID }: UserRowProps) {
  const label = `${user.display_name}, @${user.username}`;
  const identity = (
    <>
      <Avatar name={user.display_name} size="sm" />
      <View style={styles.text}>
        <AppText variant="bodyStrong" numberOfLines={1}>
          {user.display_name}
        </AppText>
        <AppText variant="caption" color="textMuted" numberOfLines={1}>
          {detail ?? `@${user.username}`}
        </AppText>
      </View>
    </>
  );
  if (onPress && !actions) {
    return (
      <Pressable
        testID={testID}
        accessibilityRole="button"
        accessibilityLabel={label}
        onPress={onPress}
        style={({ pressed }) => [styles.row, pressed && styles.pressed]}
      >
        {identity}
        <ChevronRight size={iconSize.md} color={colors.textMuted} />
      </Pressable>
    );
  }
  return (
    <View testID={testID} style={styles.row}>
      {onPress ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={label}
          accessibilityHint="Abre su perfil"
          onPress={onPress}
          style={({ pressed }) => [styles.identity, pressed && styles.pressed]}
        >
          {identity}
        </Pressable>
      ) : (
        identity
      )}
      {actions}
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
  pressed: { opacity: interaction.pressedOpacity },
  identity: {
    flex: 1,
    minHeight: sizes.touchMin,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[3],
  },
  text: { flex: 1 },
});
