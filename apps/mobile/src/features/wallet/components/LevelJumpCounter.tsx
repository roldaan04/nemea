import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { AppText } from '@/shared/components';
import { motion, space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import type { LevelJump } from '../format';

/** Ritmo por nivel: el salto entero dura como una celebración, pero cada paso se llega a ver. */
export const LEVEL_STEP_MS = motion.slow;

/**
 * Contador de la subida de nivel: recorre de `fromLevel` a `toLevel` paso a paso, para que
 * subir del 1 al 3 se vea como un solo salto y no como dos avisos. Con «reducir movimiento»
 * muestra el nivel final directamente (nemea-design §7). La tarjeta que lo contiene ya anuncia
 * el resultado al lector de pantalla, así que el contador se oculta a la accesibilidad.
 */
export function LevelJumpCounter({
  jump,
  reduceMotion,
}: {
  jump: LevelJump;
  reduceMotion: boolean;
}) {
  const [stepped, setStepped] = useState(jump.fromLevel);
  const level = reduceMotion ? jump.toLevel : stepped;

  useEffect(() => {
    if (reduceMotion || stepped >= jump.toLevel) return undefined;
    const timer = setTimeout(() => setStepped((current) => current + 1), LEVEL_STEP_MS);
    return () => clearTimeout(timer);
  }, [reduceMotion, stepped, jump.toLevel]);

  return (
    <View
      style={styles.counter}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      testID="level-jump"
    >
      <AppText variant="display" color="xp" tabular>
        {`Nivel ${formatNumber(level)}`}
      </AppText>
      {jump.xpGained ? (
        <AppText variant="h3" color="xp" tabular>
          {`+${formatNumber(jump.xpGained)} XP`}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  counter: { alignItems: 'center', gap: space[1] },
});
