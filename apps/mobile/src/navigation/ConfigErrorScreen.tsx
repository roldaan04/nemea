import { StyleSheet, View } from 'react-native';

import { AppText, Screen } from '@/shared/components';
import { space } from '@/shared/theme';

/**
 * Configuración incompleta (variables EXPO_PUBLIC_* ausentes o inválidas). Es un error de
 * desarrollo/despliegue: dice exactamente qué variable revisar en `apps/mobile/.env`.
 */
export function ConfigErrorScreen({ errors }: { errors: string[] }) {
  return (
    <Screen title="Configuración incompleta">
      <AppText color="textMuted">
        Revisa apps/mobile/.env (plantilla en .env.example) y reinicia el servidor de Expo:
      </AppText>
      <View style={styles.list} accessibilityRole="list">
        {errors.map((error) => (
          <AppText key={error} variant="label">
            • {error}
          </AppText>
        ))}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[2] },
});
