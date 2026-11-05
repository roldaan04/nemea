import { Coins, Gem, Repeat } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { StatTile } from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

import type { ChallengeSummary } from '../types';

export type ChallengeStatsProps = Pick<
  ChallengeSummary,
  'max_attempts' | 'entry_cost_coins' | 'reward_diamonds'
>;

/**
 * Intentos · Monedas (coste) · Diamantes (rango de recompensa), con lectura completa para
 * lectores de pantalla. Las cifras las define el reto en la API (R6, R15).
 */
export function ChallengeStats({
  max_attempts,
  entry_cost_coins,
  reward_diamonds,
}: ChallengeStatsProps) {
  const [min, max] = [formatNumber(reward_diamonds.min), formatNumber(reward_diamonds.max)];
  return (
    <View style={styles.row}>
      <StatTile
        icon={Repeat}
        iconColor="text"
        value={formatNumber(max_attempts)}
        label={max_attempts === 1 ? 'Intento' : 'Intentos'}
        accessibilityLabel={pluralize(max_attempts, 'intento', 'intentos')}
      />
      <StatTile
        icon={Coins}
        iconColor="coins"
        value={formatNumber(entry_cost_coins)}
        label="Monedas"
        accessibilityLabel={`Coste: ${pluralize(entry_cost_coins, 'moneda', 'monedas')}`}
      />
      <StatTile
        icon={Gem}
        iconColor="diamonds"
        value={`${min}–${max}`}
        label="Diamantes"
        accessibilityLabel={`Recompensa: de ${min} a ${max} diamantes`}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: space[2] },
});
