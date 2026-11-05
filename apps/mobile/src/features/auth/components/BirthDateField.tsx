import { StyleSheet, TextInput, View } from 'react-native';

import { AppText } from '@/shared/components';
import { borderWidth, colors, radius, sizes, space, typography } from '@/shared/theme';

import type { BirthDateInput } from '../validation';

export type BirthDateFieldProps = {
  value: BirthDateInput;
  onChange: (value: BirthDateInput) => void;
  error?: string;
};

const PARTS: { key: keyof BirthDateInput; label: string; placeholder: string; max: number }[] = [
  { key: 'day', label: 'Día', placeholder: 'DD', max: 2 },
  { key: 'month', label: 'Mes', placeholder: 'MM', max: 2 },
  { key: 'year', label: 'Año', placeholder: 'AAAA', max: 4 },
];

/**
 * Fecha de nacimiento en tres campos numéricos (DD/MM/AAAA): accesible, sin selector nativo y
 * fácil de probar. Es un dato privado: se usa solo para comprobar la edad mínima.
 */
export function BirthDateField({ value, onChange, error }: BirthDateFieldProps) {
  return (
    <View style={styles.container}>
      <AppText variant="label" color="textMuted">
        Fecha de nacimiento
      </AppText>
      <View style={styles.row}>
        {PARTS.map(({ key, label, placeholder, max }) => (
          <TextInput
            key={key}
            accessibilityLabel={`${label} de nacimiento`}
            accessibilityHint={error}
            value={value[key]}
            onChangeText={(text) => onChange({ ...value, [key]: text.replace(/\D/g, '') })}
            placeholder={placeholder}
            placeholderTextColor={colors.textMuted}
            selectionColor={colors.primary}
            keyboardType="number-pad"
            maxLength={max}
            style={[styles.input, key === 'year' && styles.year, error ? styles.error : null]}
          />
        ))}
      </View>
      {error ? (
        <AppText variant="label" color="danger" accessibilityLiveRegion="polite">
          {error}
        </AppText>
      ) : (
        <AppText variant="caption" color="textMuted">
          Es privada: solo la usamos para comprobar tu edad.
        </AppText>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: space[1] },
  row: { flexDirection: 'row', gap: space[2] },
  input: {
    // flexBasis 0 + minWidth 0: los campos reparten el ancho aunque tengan tamaño intrínseco.
    flex: 1,
    flexBasis: 0,
    minWidth: 0,
    minHeight: sizes.inputHeight,
    borderRadius: radius.md,
    borderWidth: borderWidth.hairline,
    borderColor: colors.borderStrong,
    backgroundColor: colors.surface,
    color: colors.text,
    textAlign: 'center',
    ...typography.body,
    fontVariant: ['tabular-nums'],
  },
  year: { flex: 1.5 },
  error: { borderColor: colors.danger, borderWidth: borderWidth.strong },
});
