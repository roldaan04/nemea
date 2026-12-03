import { Coins, Gem } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText } from '@/shared/components';
import { colors, iconSize, space } from '@/shared/theme';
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
      <View style={styles.item}>
        <Coins size={iconSize.md} color={colors.coins} fill={colors.coins} />
        <AppText variant="bodyStrong" tabular>
          {formatNumber(coins)}
        </AppText>
      </View>
      <View style={styles.item}>
        <Gem size={iconSize.md} color={colors.diamonds} fill={colors.diamonds} />
        <AppText variant="bodyStrong" tabular>
          {formatNumber(diamonds)}
        </AppText>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[4] },
  item: { flexDirection: 'row', alignItems: 'center', gap: space[1] },
});
