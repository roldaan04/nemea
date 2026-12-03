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
  /** Acciones a la derecha (botones). Si hay `onPress` y no hay acciones, se muestra un chevron. */
  actions?: ReactNode;
  onPress?: () => void;
  testID?: string;
};

/** Fila de persona: avatar · nombre · detalle · acciones. */
export function UserRow({ user, detail, actions, onPress, testID }: UserRowProps) {
  const content = (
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
      {actions ?? (onPress ? <ChevronRight size={iconSize.md} color={colors.textMuted} /> : null)}
    </>
  );
  if (onPress && !actions) {
    return (
      <Pressable
        testID={testID}
        accessibilityRole="button"
        accessibilityLabel={`${user.display_name}, @${user.username}`}
        onPress={onPress}
        style={({ pressed }) => [styles.row, pressed && styles.pressed]}
      >
        {content}
      </Pressable>
    );
  }
  return (
    <View testID={testID} style={styles.row}>
      {content}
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
  text: { flex: 1 },
});
