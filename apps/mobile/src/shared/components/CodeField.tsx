import { StyleSheet } from 'react-native';

import { typography } from '@/shared/theme';

import { TextField } from './TextField';

export type CodeFieldProps = {
  value: string;
  onChange: (code: string) => void;
  length: number;
  error?: string;
  onComplete?: (code: string) => void;
};

/**
 * Campo para el código de un solo uso del email. Solo dígitos, cifras tabulares y
 * autocompletado del sistema (iOS `oneTimeCode`, Android `one-time-code`).
 */
export function CodeField({ value, onChange, length, error, onComplete }: CodeFieldProps) {
  return (
    <TextField
      label={`Código de ${length} dígitos`}
      value={value}
      onChangeText={(text) => {
        const digits = text.replace(/\D/g, '').slice(0, length);
        onChange(digits);
        if (digits.length === length) onComplete?.(digits);
      }}
      keyboardType="number-pad"
      textContentType="oneTimeCode"
      autoComplete="one-time-code"
      maxLength={length}
      error={error}
      inputStyle={styles.code}
    />
  );
}

const styles = StyleSheet.create({
  code: { ...typography.h2, fontVariant: ['tabular-nums'], textAlign: 'center' },
});
