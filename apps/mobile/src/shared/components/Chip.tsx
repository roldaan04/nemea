import { StyleSheet, View } from 'react-native';

import type { IconName } from '@/shared/icons/registry';
import { borderWidth, colors, radius, sizes, space } from '@/shared/theme';
import { formatNumber, NBSP, pluralize } from '@/shared/util/format';

import { AppIcon, type IconVariant } from './AppIcon';
import { AppText, type TextColor } from './AppText';
import { LeagueBadge } from './LeagueBadge';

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
  icon: IconName;
  iconColor: TextColor;
  /** Métricas de sistema económico/competitivo: `status` (relleno); el resto, trazo. */
  variant: IconVariant;
  label: string;
  /** Lectura completa para lectores de pantalla cuando la etiqueta visible es una cifra. */
  accessibilityLabel: string;
};

type MetricChipProps = Exclude<ChipProps, { kind: 'league' | 'free' | 'soloFree' }>;

function chipContent(props: MetricChipProps): ChipContent {
  switch (props.kind) {
    case 'attempts': {
      const label = pluralize(props.count, 'intento', 'intentos');
      return {
        icon: 'attempts',
        iconColor: 'textMuted',
        variant: 'functional',
        label,
        accessibilityLabel: label,
      };
    }
    case 'cost':
      return {
        icon: 'coins',
        iconColor: 'coins',
        variant: 'status',
        label: formatNumber(props.coins),
        accessibilityLabel: `Coste: ${pluralize(props.coins, 'moneda', 'monedas')}`,
      };
    case 'rewardDiamonds': {
      const [min, max] = [formatNumber(props.min), formatNumber(props.max)];
      return {
        icon: 'diamond',
        iconColor: 'diamonds',
        variant: 'status',
        label: `${min}–${max}`,
        accessibilityLabel: `Recompensa: de ${min} a ${max} diamantes`,
      };
    }
    case 'percentile':
      return {
        icon: 'trophy',
        iconColor: 'ranking',
        variant: 'status',
        label: `Top ${formatNumber(props.percent)}${NBSP}%`,
        accessibilityLabel: `Top ${formatNumber(props.percent)} por ciento`,
      };
  }
}

/** Pill informativa (no pulsable) con icono y texto: nunca depende solo del color. */
export function Chip(props: ChipProps) {
  if (props.kind === 'league' || props.kind === 'free' || props.kind === 'soloFree') {
    return <LeagueBadge mode={props.kind} />;
  }
  const { icon, iconColor, variant, label, accessibilityLabel } = chipContent(props);
  return (
    <View
      style={styles.chip}
      accessible
      accessibilityRole="text"
      accessibilityLabel={accessibilityLabel}
    >
      <AppIcon name={icon} variant={variant} size="sm" color={iconColor} />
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
