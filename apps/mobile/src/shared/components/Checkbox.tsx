import { Check } from 'lucide-react-native';
import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { borderWidth, colors, iconSize, radius, sizes, space } from '@/shared/theme';

import { AppText } from './AppText';

export type CheckboxProps = {
  checked: boolean;
  onChange: (checked: boolean) => void;
  /** Texto accesible completo (lo que lee el lector de pantalla). */
  accessibilityLabel: string;
  /** Contenido visible; puede incluir enlaces (p. ej. a Términos y Privacidad). */
  children: ReactNode;
  error?: string;
};

// Caja visual de la casilla: el área táctil completa la cubre la fila entera (≥ 44).
const BOX_SIZE = space[6];

/** Casilla de verificación. Nunca premarcada por defecto: lo decide quien la usa. */
export function Checkbox({
  checked,
  onChange,
  accessibilityLabel,
  children,
  error,
}: CheckboxProps) {
  return (
    <View style={styles.container}>
      <View style={styles.row}>
        <Pressable
          accessibilityRole="checkbox"
          accessibilityState={{ checked }}
          accessibilityLabel={accessibilityLabel}
          accessibilityHint={error}
          onPress={() => onChange(!checked)}
          hitSlop={space[2]}
          style={styles.boxTouch}
        >
          <View style={[styles.box, checked && styles.boxChecked, error ? styles.boxError : null]}>
            {checked ? <Check size={iconSize.sm} color={colors.onPrimary} strokeWidth={3} /> : null}
          </View>
        </Pressable>
        <View style={styles.label}>{children}</View>
      </View>
      {error ? (
        <AppText variant="label" color="danger" accessibilityLiveRegion="polite">
          {error}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: space[1] },
  row: { flexDirection: 'row', alignItems: 'flex-start', gap: space[1] },
  boxTouch: {
    minWidth: sizes.touchMin,
    minHeight: sizes.touchMin,
    alignItems: 'center',
    justifyContent: 'center',
  },
  box: {
    width: BOX_SIZE,
    height: BOX_SIZE,
    borderRadius: radius.sm,
    borderWidth: borderWidth.strong,
    borderColor: colors.borderStrong,
    alignItems: 'center',
    justifyContent: 'center',
  },
  boxChecked: { backgroundColor: colors.primary, borderColor: colors.primary },
  boxError: { borderColor: colors.danger },
  label: { flex: 1, paddingTop: space[3] },
});
