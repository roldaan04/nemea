import { Coins, Gem, Repeat, Trophy, type LucideIcon } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { borderWidth, colors, iconSize, radius, sizes, space } from '@/shared/theme';
import { formatNumber, NBSP, pluralize } from '@/shared/util/format';

import { AppText, type TextColor } from './AppText';

/**
 * Variantes semánticas del chip (componentes.md). Un color, un significado: trofeo y todo lo de
 * ranking en `ranking`; `coins` solo para monedas; `diamonds` para diamantes.
 */
export type ChipProps =
  | { kind: 'league' }
  | { kind: 'free' }
  | { kind: 'soloFree' }
  | { kind: 'attempts'; count: number }
  | { kind: 'cost'; coins: number }
  | { kind: 'rewardDiamonds'; min: number; max: number }
  | { kind: 'percentile'; percent: number };

type ChipContent = {
  icon: LucideIcon;
  iconColor: TextColor;
  /** Iconos de sistema económico/competitivo van rellenos (nemea-design §5). */
  filled: boolean;
  label: string;
  /** Lectura completa para lectores de pantalla cuando la etiqueta visible es una cifra. */
  accessibilityLabel: string;
};

function chipContent(props: ChipProps): ChipContent {
  switch (props.kind) {
    case 'league':
      return {
        icon: Trophy,
        iconColor: 'ranking',
        filled: true,
        label: 'Liga',
        accessibilityLabel: 'Reto de Liga',
      };
    case 'free':
      return {
        icon: Gem,
        iconColor: 'diamonds',
        filled: true,
        label: 'Libre',
        accessibilityLabel: 'Reto Libre',
      };
    // Reto no elegible para Liga (decisión #22): solo se puede jugar en modo Libre.
    case 'soloFree':
      return {
        icon: Gem,
        iconColor: 'diamonds',
        filled: true,
        label: 'Solo libre',
        accessibilityLabel: 'Reto solo libre',
      };
    case 'attempts': {
      const label = pluralize(props.count, 'intento', 'intentos');
      return {
        icon: Repeat,
        iconColor: 'textMuted',
        filled: false,
        label,
        accessibilityLabel: label,
      };
    }
    case 'cost':
      return {
        icon: Coins,
        iconColor: 'coins',
        filled: true,
        label: formatNumber(props.coins),
        accessibilityLabel: `Coste: ${pluralize(props.coins, 'moneda', 'monedas')}`,
      };
    case 'rewardDiamonds': {
      const [min, max] = [formatNumber(props.min), formatNumber(props.max)];
      return {
        icon: Gem,
        iconColor: 'diamonds',
        filled: true,
        label: `${min}–${max}`,
        accessibilityLabel: `Recompensa: de ${min} a ${max} diamantes`,
      };
    }
    case 'percentile':
      return {
        icon: Trophy,
        iconColor: 'ranking',
        filled: true,
        label: `Top ${formatNumber(props.percent)}${NBSP}%`,
        accessibilityLabel: `Top ${formatNumber(props.percent)} por ciento`,
      };
  }
}

/** Pill informativa (no pulsable) con icono y texto: nunca depende solo del color. */
export function Chip(props: ChipProps) {
  const { icon: Icon, iconColor, filled, label, accessibilityLabel } = chipContent(props);
  return (
    <View
      style={styles.chip}
      accessible
      accessibilityRole="text"
      accessibilityLabel={accessibilityLabel}
    >
      <Icon
        size={iconSize.sm}
        color={colors[iconColor]}
        fill={filled ? colors[iconColor] : 'none'}
      />
      <AppText variant="label" maxFontSizeMultiplier={1.3} numberOfLines={1}>
        {label}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    gap: space[1],
    minHeight: sizes.chipHeight,
    paddingHorizontal: space[3],
    borderRadius: radius.full,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
});
