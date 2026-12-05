import { StyleSheet, View } from 'react-native';

import type { IconName } from '@/shared/icons/registry';
import { borderWidth, colors, radius, sizes, space } from '@/shared/theme';

import { AppIcon, type IconTint } from './AppIcon';
import { AppText } from './AppText';

export type StatBadgeProps = {
  icon: IconName;
  /** Color del sistema que representa (coins, diamonds, xp, ranking…). */
  tint: IconTint;
  /** Cifra ya formateada. */
  value: string;
  /** Unidad visible opcional ("XP", "pts"). */
  label?: string;
  /** Lectura completa ("1.320 monedas"); por defecto, cifra + etiqueta. */
  accessibilityLabel?: string;
};

/**
 * Métrica compacta en pill: icono duotono en un círculo teñido + cifra tabular (+ unidad). Para
 * saldos y contadores en cabeceras; en rejillas de 3 se usa `StatTile`.
 */
export function StatBadge({ icon, tint, value, label, accessibilityLabel }: StatBadgeProps) {
  return (
    <View
      style={styles.badge}
      accessible
      accessibilityRole="text"
      accessibilityLabel={accessibilityLabel ?? [value, label].filter(Boolean).join(' ')}
    >
      <AppIcon name={icon} variant="reward" size="sm" container={tint} />
      <AppText variant="bodyStrong" tabular maxFontSizeMultiplier={1.3} numberOfLines={1}>
        {value}
      </AppText>
      {label ? (
        <AppText variant="label" color="textMuted" maxFontSizeMultiplier={1.3} numberOfLines={1}>
          {label}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[2],
    minHeight: sizes.chipHeight,
    paddingLeft: space[1],
    paddingRight: space[3],
    borderRadius: radius.full,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
});
