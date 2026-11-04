import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';

import { borderWidth, colors, interaction, radius, space } from '@/shared/theme';

type CardBaseProps = {
  children: ReactNode;
  /** `false` para contenido a sangre (p. ej. foto a la izquierda en ChallengeCard). */
  padded?: boolean;
  style?: StyleProp<ViewStyle>;
};

/** Si la tarjeta es pulsable, la etiqueta accesible es obligatoria (lo exige el tipo). */
export type CardProps = CardBaseProps &
  (
    | { onPress?: undefined; accessibilityLabel?: string }
    | { onPress: () => void; accessibilityLabel: string; accessibilityHint?: string }
  );

/** Contenedor `surface` con borde fino: base de tarjetas de reto, ranking y paneles. */
export function Card(props: CardProps) {
  const { children, padded = true, style } = props;
  const containerStyle = [styles.card, padded && styles.padded, style];

  if (props.onPress) {
    return (
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={props.accessibilityLabel}
        accessibilityHint={props.accessibilityHint}
        onPress={props.onPress}
        style={({ pressed }) => [containerStyle, pressed && styles.pressed]}
      >
        {children}
      </Pressable>
    );
  }

  return (
    <View style={containerStyle} accessibilityLabel={props.accessibilityLabel}>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
    overflow: 'hidden',
  },
  padded: { padding: space[4] },
  pressed: {
    backgroundColor: colors.surfaceRaised,
    transform: [{ scale: interaction.pressedScale }],
  },
});
