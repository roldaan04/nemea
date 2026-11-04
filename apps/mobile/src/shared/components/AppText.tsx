import { Text, type TextProps } from 'react-native';

import { colors, typography } from '@/shared/theme';

export type TypographyVariant = keyof typeof typography;

/** Tokens de color utilizables como color de texto (excluye los degradados). */
export type TextColor = {
  [K in keyof typeof colors]: (typeof colors)[K] extends string ? K : never;
}[keyof typeof colors];

export type AppTextProps = TextProps & {
  variant?: TypographyVariant;
  color?: TextColor;
  /** Cifras de ancho fijo para contadores, puntos y tiempos (nemea-design §2). */
  tabular?: boolean;
};

/**
 * Texto base de la app: aplica la escala tipográfica y el color desde los tokens. Respeta el
 * escalado de fuente del sistema; los componentes compactos limitan `maxFontSizeMultiplier`.
 */
export function AppText({
  variant = 'body',
  color = 'text',
  tabular = false,
  style,
  ...rest
}: AppTextProps) {
  return (
    <Text
      style={[
        typography[variant],
        { color: colors[color] },
        tabular && { fontVariant: ['tabular-nums'] },
        style,
      ]}
      {...rest}
    />
  );
}
