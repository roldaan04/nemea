import { StyleSheet, View } from 'react-native';

import { AppText, Avatar } from '@/shared/components';
import { space } from '@/shared/theme';

export type HomeHeaderProps = { displayName: string };

/**
 * Cabecera de Inicio: avatar y saludo. Nivel y saldos (BalancePill) vuelven cuando la API los
 * tenga (Fases 3 y 5).
 */
export function HomeHeader({ displayName }: HomeHeaderProps) {
  return (
    <View style={styles.row}>
      <Avatar name={displayName} />
      <AppText
        variant="bodyStrong"
        accessibilityRole="header"
        numberOfLines={1}
        style={styles.greeting}
      >
        ¡Hola, {displayName}!
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[3], paddingTop: space[3] },
  greeting: { flex: 1 },
});
