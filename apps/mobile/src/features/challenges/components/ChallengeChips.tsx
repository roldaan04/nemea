import { StyleSheet, View } from 'react-native';

import { Chip } from '@/shared/components';
import { space } from '@/shared/theme';

import type { ChallengeSummary } from '../types';

export type ChallengeChipsProps = Pick<
  ChallengeSummary,
  'league_eligible' | 'max_attempts' | 'entry_cost_coins'
>;

/**
 * Fila de chips de un reto: modalidad, intentos y coste (componentes.md · ChallengeCard).
 * Modalidad: «Liga» si el reto es elegible para Liga; «Solo libre» si no (decisión #22).
 */
export function ChallengeChips({
  league_eligible,
  max_attempts,
  entry_cost_coins,
}: ChallengeChipsProps) {
  return (
    <View style={styles.row}>
      <Chip kind={league_eligible ? 'league' : 'soloFree'} />
      <Chip kind="attempts" count={max_attempts} />
      <Chip kind="cost" coins={entry_cost_coins} />
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: space[2] },
});
