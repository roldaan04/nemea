import { AppIcon } from './AppIcon';
import { useNetInfo } from '@react-native-community/netinfo';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors, space } from '@/shared/theme';

import { AppText } from './AppText';

/** Aviso global de «sin conexión» (estado offline de nemea-design §10). */
export function OfflineBanner() {
  const { isConnected } = useNetInfo();
  const insets = useSafeAreaInsets();

  // `null` = aún desconocido: no se muestra para evitar parpadeos al arrancar.
  if (isConnected !== false) return null;

  return (
    <View
      style={[styles.banner, { paddingTop: insets.top + space[2] }]}
      accessibilityRole="alert"
      accessibilityLiveRegion="polite"
    >
      <AppIcon name="noConnection" variant="status" size="sm" color="text" />
      <AppText variant="label">Sin conexión. Revisa tu red.</AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space[2],
    paddingBottom: space[2],
    backgroundColor: colors.surfaceRaised,
  },
});
