import { useEffect, useState } from 'react';
import {
  Animated,
  Easing,
  type DimensionValue,
  type StyleProp,
  type ViewStyle,
} from 'react-native';

import { useReduceMotion } from '@/shared/hooks/useReduceMotion';
import { colors, interaction, motion, radius as radii } from '@/shared/theme';

export type SkeletonProps = {
  width: DimensionValue;
  height: number;
  radius?: keyof typeof radii;
  style?: StyleProp<ViewStyle>;
};

/**
 * Bloque de carga `surface` con pulso suave. Con «reducir movimiento» activo queda estático.
 * Es decorativo: la pantalla que lo usa anuncia el estado de carga con su propia etiqueta.
 */
export function Skeleton({ width, height, radius = 'md', style }: SkeletonProps) {
  const reduceMotion = useReduceMotion();
  // Valor animado estable entre renders (inicialización perezosa, sin leer refs en el render).
  const [opacity] = useState(() => new Animated.Value(1));

  useEffect(() => {
    if (reduceMotion) {
      opacity.setValue(1);
      return;
    }
    const step = (toValue: number) =>
      Animated.timing(opacity, {
        toValue,
        duration: motion.pulse,
        easing: Easing.inOut(Easing.ease),
        useNativeDriver: true,
      });
    const pulse = Animated.loop(Animated.sequence([step(interaction.skeletonMinOpacity), step(1)]));
    pulse.start();
    return () => pulse.stop();
  }, [reduceMotion, opacity]);

  return (
    <Animated.View
      testID="skeleton"
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      style={[
        { width, height, borderRadius: radii[radius], backgroundColor: colors.skeleton, opacity },
        style,
      ]}
    />
  );
}
