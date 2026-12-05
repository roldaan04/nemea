import { StyleSheet, View } from 'react-native';

import { StatBadge } from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

export type BalancePillProps = { coins: number; diamonds: number };

/**
 * Saldos de monedas y diamantes en la cabecera de Inicio. Solo muestra lo que envía el backend.
 * Quien lo usa decide si es pulsable (Inicio lo envuelve en un botón hacia el monedero).
 */
export function BalancePill({ coins, diamonds }: BalancePillProps) {
  return (
    <View
      style={styles.row}
      accessible
      accessibilityRole="text"
      accessibilityLabel={`${pluralize(coins, 'moneda', 'monedas')}, ${pluralize(diamonds, 'diamante', 'diamantes')}`}
    >
      <StatBadge icon="coins" tint="coins" value={formatNumber(coins)} />
      <StatBadge icon="diamond" tint="diamonds" value={formatNumber(diamonds)} />
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
});
