import { StyleSheet, View } from 'react-native';

import type { IconName } from '@/shared/icons/registry';
import { borderWidth, iconTints, radius, sizes, space } from '@/shared/theme';

import { AppIcon, tintColor, type IconTint } from './AppIcon';
import { AppText } from './AppText';

/** `soloFree`: reto no elegible para Liga (decisión #22), solo se juega en Libre. */
export type LeagueMode = 'league' | 'free' | 'soloFree';

const MODES: Record<
  LeagueMode,
  { icon: IconName; tint: IconTint; label: string; accessibilityLabel: string }
> = {
  league: { icon: 'trophy', tint: 'ranking', label: 'Liga', accessibilityLabel: 'Reto de Liga' },
  free: { icon: 'diamond', tint: 'diamonds', label: 'Libre', accessibilityLabel: 'Reto Libre' },
  soloFree: {
    icon: 'diamond',
    tint: 'diamonds',
    label: 'Solo libre',
    accessibilityLabel: 'Reto solo libre',
  },
};

export type LeagueBadgeProps = { mode: LeagueMode };

/**
 * Modo de juego de un reto: pill teñida con icono relleno + texto. Liga va en `ranking` (puntúa
 * para el ranking) y Libre en `diamonds`; nunca solo color (nemea-design §10).
 */
export function LeagueBadge({ mode }: LeagueBadgeProps) {
  const { icon, tint, label, accessibilityLabel } = MODES[mode];
  return (
    <View
      style={[
        styles.badge,
        { backgroundColor: iconTints[tint].background, borderColor: iconTints[tint].border },
      ]}
      accessible
      accessibilityRole="text"
      accessibilityLabel={accessibilityLabel}
    >
      <AppIcon name={icon} variant="status" size="sm" color={tintColor(tint)} />
      <AppText variant="label" maxFontSizeMultiplier={1.3} numberOfLines={1}>
        {label}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    gap: space[1],
    minHeight: sizes.chipHeight,
    paddingHorizontal: space[3],
    borderRadius: radius.full,
    borderWidth: borderWidth.hairline,
  },
});
