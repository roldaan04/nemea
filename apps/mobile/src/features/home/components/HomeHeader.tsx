import { Star } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';

import { BalancePill } from '@/features/wallet/components/BalancePill';
import { AppText, Avatar } from '@/shared/components';
import { colors, iconSize, interaction, sizes, space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

export type HeaderBalances = { coins: number; diamonds: number; level: number };

export type HomeHeaderProps = {
  displayName: string;
  /** Nulo mientras carga o si falla: Inicio no se bloquea por el monedero. */
  balances: HeaderBalances | null;
  onOpenWallet: () => void;
};

/** Cabecera de Inicio: avatar, saludo con nivel y saldos (pulsables → monedero). */
export function HomeHeader({ displayName, balances, onOpenWallet }: HomeHeaderProps) {
  return (
    <View style={styles.row}>
      <Avatar name={displayName} />
      <View style={styles.greeting}>
        <AppText variant="bodyStrong" accessibilityRole="header" numberOfLines={1}>
          ¡Hola, {displayName}!
        </AppText>
        {balances ? (
          <View style={styles.level}>
            <Star size={iconSize.sm} color={colors.xp} fill={colors.xp} />
            <AppText variant="label" color="textMuted">
              Nivel {formatNumber(balances.level)}
            </AppText>
          </View>
        ) : null}
      </View>
      {balances ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`Monedero: ${pluralize(balances.coins, 'moneda', 'monedas')}, ${pluralize(balances.diamonds, 'diamante', 'diamantes')}`}
          onPress={onOpenWallet}
          hitSlop={space[2]}
          style={({ pressed }) => [styles.balances, pressed && styles.pressed]}
        >
          <BalancePill coins={balances.coins} diamonds={balances.diamonds} />
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[3], paddingTop: space[3] },
  greeting: { flex: 1, gap: space[1] },
  level: { flexDirection: 'row', alignItems: 'center', gap: space[1] },
  balances: { minHeight: sizes.touchMin, justifyContent: 'center' },
  pressed: { opacity: interaction.pressedOpacity },
});
