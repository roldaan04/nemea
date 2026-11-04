import type { LucideIcon } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { borderWidth, colors, iconSize, radius, space } from '@/shared/theme';

import { AppText, type TextColor } from './AppText';

export type StatTileProps = {
  icon: LucideIcon;
  /** Color funcional del sistema que representa (coins, diamonds, ranking, xp) o primary. */
  iconColor: TextColor;
  /** Cifra ya formateada ("150", "50–200", "00:42"). */
  value: string;
  label: string;
  /** Lectura completa si la cifra sola no se entiende ("Recompensa: de 50 a 200 diamantes"). */
  accessibilityLabel?: string;
};

/** Icono + cifra grande tabular + etiqueta. Se usa en grupos de 3 con gap 8. */
export function StatTile({
  icon: Icon,
  iconColor,
  value,
  label,
  accessibilityLabel,
}: StatTileProps) {
  return (
    <View
      style={styles.tile}
      accessible
      accessibilityRole="text"
      accessibilityLabel={accessibilityLabel ?? `${value} ${label}`}
    >
      <Icon size={iconSize.lg} color={colors[iconColor]} />
      <AppText variant="h2" tabular numberOfLines={1} adjustsFontSizeToFit>
        {value}
      </AppText>
      <AppText variant="caption" color="textMuted" numberOfLines={1}>
        {label}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  tile: {
    flex: 1,
    alignItems: 'center',
    gap: space[1],
    paddingVertical: space[3],
    paddingHorizontal: space[2],
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
});
