import { StyleSheet, View } from 'react-native';

import { Isotipo } from '@/shared/components';
import { colors } from '@/shared/theme';

// Ancho del isotipo en el splash (igual que el splash nativo: transición sin salto).
const SPLASH_LOGO_WIDTH = 200;

/** Pantalla mientras se restaura la sesión. El Bloque 3 la sustituye por el splash animado. */
export function LoadingSplash() {
  return (
    <View
      style={styles.container}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel="Cargando"
    >
      <Isotipo width={SPLASH_LOGO_WIDTH} decorative />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.bg,
  },
});
