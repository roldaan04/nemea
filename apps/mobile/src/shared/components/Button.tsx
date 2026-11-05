import type { LucideIcon } from 'lucide-react-native';
import { ActivityIndicator, Pressable, StyleSheet, View } from 'react-native';

import { borderWidth, colors, iconSize, interaction, radius, sizes, space } from '@/shared/theme';

import { AppText, type TextColor } from './AppText';

/** `destructive`: acciones irreversibles (eliminar cuenta). Texto en `danger`, sin relleno. */
export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'destructive';

export type ButtonProps = {
  label: string;
  onPress: () => void;
  variant?: ButtonVariant;
  size?: 'md' | 'lg';
  loading?: boolean;
  disabled?: boolean;
  icon?: LucideIcon;
  /** `end` para enlaces tipo «Ver todos ›». */
  iconPosition?: 'start' | 'end';
  fullWidth?: boolean;
  accessibilityHint?: string;
};

const LABEL_COLOR: Record<ButtonVariant, TextColor> = {
  primary: 'onPrimary',
  secondary: 'primary',
  ghost: 'primary',
  destructive: 'danger',
};

/**
 * Botón de acción. Un único `primary` visible por pantalla (nemea-design). En `loading` mantiene
 * su ancho (el texto queda invisible bajo el spinner) e ignora pulsaciones.
 */
export function Button({
  label,
  onPress,
  variant = 'primary',
  size = 'lg',
  loading = false,
  disabled = false,
  icon: Icon,
  iconPosition = 'start',
  fullWidth = false,
  accessibilityHint,
}: ButtonProps) {
  const inactive = disabled || loading;
  const labelColor = LABEL_COLOR[variant];

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityHint={accessibilityHint}
      accessibilityState={{ disabled: inactive, busy: loading }}
      disabled={inactive}
      onPress={onPress}
      style={({ pressed }) => [
        styles.base,
        { minHeight: size === 'lg' ? sizes.buttonHeight : sizes.touchMin },
        styles[variant],
        fullWidth && styles.fullWidth,
        pressed && styles.pressed,
        pressed && variant === 'primary' && styles.primaryPressed,
        disabled && styles.disabled,
      ]}
    >
      <View style={[styles.content, loading && styles.hidden]}>
        {Icon && iconPosition === 'start' ? (
          <Icon size={iconSize.md} color={colors[labelColor]} />
        ) : null}
        <AppText variant="bodyStrong" color={labelColor} numberOfLines={1}>
          {label}
        </AppText>
        {Icon && iconPosition === 'end' ? (
          <Icon size={iconSize.md} color={colors[labelColor]} />
        ) : null}
      </View>
      {loading ? (
        <ActivityIndicator style={StyleSheet.absoluteFill} color={colors[labelColor]} />
      ) : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    borderRadius: radius.md,
    paddingHorizontal: space[5],
    alignItems: 'center',
    justifyContent: 'center',
    alignSelf: 'flex-start',
  },
  primary: { backgroundColor: colors.primary },
  primaryPressed: { backgroundColor: colors.primaryPressed },
  secondary: {
    backgroundColor: 'transparent',
    borderWidth: borderWidth.hairline,
    borderColor: colors.secondary,
  },
  ghost: { backgroundColor: 'transparent', paddingHorizontal: space[2] },
  destructive: { backgroundColor: 'transparent', paddingHorizontal: space[2] },
  fullWidth: { alignSelf: 'stretch' },
  pressed: {
    transform: [{ scale: interaction.pressedScale }],
    opacity: interaction.pressedOpacity,
  },
  disabled: { opacity: interaction.disabledOpacity },
  content: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  hidden: { opacity: 0 },
});
