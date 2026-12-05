import { StyleSheet, View } from 'react-native';

import { ICONS, type IconName } from '@/shared/icons/registry';
import {
  borderWidth,
  colors,
  iconContainer,
  iconDuotoneOpacity,
  iconSize,
  iconTints,
  iconWeight,
  radius,
} from '@/shared/theme';

import type { TextColor } from './AppText';

/** Categoría visual del icono (ADR 0010): decide el peso del trazo. */
export type IconVariant = keyof typeof iconWeight;
export type IconSize = keyof typeof iconSize;
export type IconTint = keyof typeof iconTints;

/** Color del icono que va con cada tinte de contenedor (`neutral` → texto). */
export function tintColor(tint: IconTint): TextColor {
  return tint === 'neutral' ? 'text' : tint;
}

export type AppIconProps = {
  name: IconName;
  /** `functional` (trazo, por defecto) · `status` (relleno) · `reward` (duotono). */
  variant?: IconVariant;
  size?: IconSize;
  /** Por defecto, el del contenedor (si lo hay) o `text`. */
  color?: TextColor;
  /** Si se indica, el icono va dentro de un contenedor teñido con ese color de sistema. */
  container?: IconTint;
  /** Forma del contenedor: círculo (por defecto) o cuadrado redondeado. */
  shape?: 'circle' | 'rounded';
  /** Solo si el icono comunica algo por sí mismo; si no, es decorativo y se oculta. */
  accessibilityLabel?: string;
  testID?: string;
};

/**
 * Icono de la app (Phosphor a través del registro semántico). Las pantallas nunca importan la
 * librería: piden un nombre (`'coins'`) y una categoría, y el peso, el tamaño y el contenedor salen
 * de los tokens.
 */
export function AppIcon({
  name,
  variant = 'functional',
  size = 'md',
  color,
  container,
  shape = 'circle',
  accessibilityLabel,
  testID,
}: AppIconProps) {
  const Glyph = ICONS[name];
  const glyph = (
    <Glyph
      size={iconSize[size]}
      color={colors[color ?? (container ? tintColor(container) : 'text')]}
      weight={iconWeight[variant]}
      duotoneOpacity={iconDuotoneOpacity}
    />
  );
  const a11y = accessibilityLabel
    ? ({ accessible: true, accessibilityRole: 'image', accessibilityLabel } as const)
    : ({
        accessibilityElementsHidden: true,
        importantForAccessibility: 'no-hide-descendants',
      } as const);

  if (!container) {
    return (
      <View testID={testID} {...a11y}>
        {glyph}
      </View>
    );
  }

  const side = iconContainer[size];
  const tint = iconTints[container];
  return (
    <View
      testID={testID}
      {...a11y}
      style={[
        styles.container,
        {
          width: side,
          height: side,
          borderRadius: shape === 'circle' ? radius.full : radius.md,
          backgroundColor: tint.background,
          borderColor: tint.border,
        },
      ]}
    >
      {glyph}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: borderWidth.hairline,
  },
});
