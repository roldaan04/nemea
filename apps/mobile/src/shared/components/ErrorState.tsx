import { CloudOff } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { colors, iconSize, space } from '@/shared/theme';

import { AppText } from './AppText';
import { Button } from './Button';

export type ErrorStateProps = {
  title?: string;
  message?: string;
  onRetry: () => void;
  /** Salida alternativa al reintento (p. ej. «Cerrar sesión» si el error impide entrar). */
  secondaryAction?: { label: string; onPress: () => void };
};

/**
 * Estado de error con mensaje humano y «Reintentar». Sin rojo: los colores de estado siguen
 * pendientes de validar (decisiones-pendientes #20).
 */
export function ErrorState({
  title = 'Algo ha fallado',
  message = 'No hemos podido cargar esto. Comprueba tu conexión y vuelve a intentarlo.',
  onRetry,
  secondaryAction,
}: ErrorStateProps) {
  return (
    <View
      testID="error-state"
      style={styles.container}
      accessibilityRole="alert"
      accessibilityLiveRegion="polite"
    >
      <CloudOff size={iconSize.xl} color={colors.secondary} accessibilityElementsHidden />
      <AppText variant="h3" accessibilityRole="header" style={styles.centered}>
        {title}
      </AppText>
      <AppText color="textMuted" style={styles.centered}>
        {message}
      </AppText>
      <Button label="Reintentar" variant="secondary" onPress={onRetry} />
      {secondaryAction ? (
        <Button label={secondaryAction.label} variant="ghost" onPress={secondaryAction.onPress} />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    gap: space[3],
    paddingVertical: space[8],
    paddingHorizontal: space[4],
  },
  centered: { textAlign: 'center' },
});
