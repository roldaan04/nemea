import { StyleSheet, View } from 'react-native';

import { Chip } from '@/shared/components';
import { space } from '@/shared/theme';

import type { ChallengeSummary } from '../types';

export type ChallengeChipsProps = Pick<ChallengeSummary, 'mode' | 'maxAttempts' | 'costCoins'>;

/** Fila de chips de un reto: modalidad, intentos y coste (componentes.md · ChallengeCard). */
export function ChallengeChips({ mode, maxAttempts, costCoins }: ChallengeChipsProps) {
  return (
    <View style={styles.row}>
      <Chip kind={mode} />
      <Chip kind="attempts" count={maxAttempts} />
      <Chip kind="cost" coins={costCoins} />
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: space[2] },
});
