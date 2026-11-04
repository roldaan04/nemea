import { StyleSheet, View } from 'react-native';

import { BalancePill } from '@/features/wallet/components/BalancePill';
import { AppText, Avatar } from '@/shared/components';
import { space } from '@/shared/theme';

import type { HomeSummary } from '../types';

export type HomeHeaderProps = Pick<HomeSummary, 'user' | 'wallet'>;

/** Cabecera de Inicio: avatar, saludo, nivel y saldos. */
export function HomeHeader({ user, wallet }: HomeHeaderProps) {
  return (
    <View style={styles.row}>
      <Avatar name={user.firstName} />
      <View style={styles.greeting}>
        <AppText variant="bodyStrong" accessibilityRole="header" numberOfLines={1}>
          ¡Hola, {user.firstName}!
        </AppText>
        <AppText variant="label" color="textMuted">
          Nivel {user.level}
        </AppText>
      </View>
      <BalancePill coins={wallet.coins} diamonds={wallet.diamonds} />
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[3], paddingTop: space[3] },
  greeting: { flex: 1 },
});
