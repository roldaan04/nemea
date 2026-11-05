import { useEffect, useState } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';

import { APP_SLOGAN_PARTS } from '@/shared/brand';
import { AppText, Isotipo, Wordmark } from '@/shared/components';
import { useReduceMotion } from '@/shared/hooks/useReduceMotion';
import { colors, motion, space } from '@/shared/theme';

// Mismo ancho que el splash nativo: la transición nativo → JS no da saltos.
const SPLASH_LOGO_WIDTH = 200;
const WORDMARK_WIDTH = 240;

export type LoadingSplashProps = {
  /** Se llama al terminar la animación de entrada (el splash puede seguir si aún carga). */
  onIntroFinished?: () => void;
};

/**
 * Splash animado de marca: isotipo (ya visible desde el splash nativo) → wordmark → slogan, con
 * «Supéralo.» en `primary`. Con «reducir movimiento» todo aparece sin animación.
 */
export function LoadingSplash({ onIntroFinished }: LoadingSplashProps) {
  const reduceMotion = useReduceMotion();
  const [wordmark] = useState(() => new Animated.Value(0));
  const [slogan] = useState(() => new Animated.Value(0));

  useEffect(() => {
    if (reduceMotion) {
      wordmark.setValue(1);
      slogan.setValue(1);
      onIntroFinished?.();
      return;
    }
    const fadeIn = (value: Animated.Value) =>
      Animated.timing(value, {
        toValue: 1,
        duration: motion.splash / 3,
        easing: Easing.out(Easing.ease),
        useNativeDriver: true,
      });
    const intro = Animated.sequence([fadeIn(wordmark), fadeIn(slogan)]);
    intro.start();
    // La navegación nunca espera al callback de una animación: si fallara en algún dispositivo,
    // la app se quedaría en el splash. La entrada termina por tiempo.
    const timer = setTimeout(() => onIntroFinished?.(), motion.splash);
    return () => {
      intro.stop();
      clearTimeout(timer);
    };
  }, [reduceMotion, wordmark, slogan, onIntroFinished]);

  const [first, second, last] = APP_SLOGAN_PARTS;

  return (
    <View
      style={styles.container}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel="Cargando"
    >
      <Isotipo width={SPLASH_LOGO_WIDTH} decorative />
      <Animated.View style={[styles.brand, { opacity: wordmark }]}>
        <Wordmark width={WORDMARK_WIDTH} decorative />
      </Animated.View>
      <Animated.View style={{ opacity: slogan }}>
        <AppText variant="h3">
          {first} {second}{' '}
          <AppText variant="h3" color="primary">
            {last}
          </AppText>
        </AppText>
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.bg,
    gap: space[2],
  },
  brand: { marginTop: space[4] },
});
