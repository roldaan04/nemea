import { CircleExclamationPoint, Eye, EyeOff } from 'lucide-react-native';
import { useState } from 'react';
import {
  Pressable,
  StyleSheet,
  TextInput,
  View,
  type StyleProp,
  type TextInputProps,
  type TextStyle,
} from 'react-native';

import { borderWidth, colors, iconSize, radius, sizes, space, typography } from '@/shared/theme';

import { AppText } from './AppText';

export type TextFieldProps = Omit<TextInputProps, 'style' | 'placeholderTextColor'> & {
  label: string;
  /** Mensaje de error (icono + texto, nunca solo color). */
  error?: string;
  /** Ayuda bajo el campo cuando no hay error. */
  hint?: string;
  /** Campo de contraseña con botón para mostrarla u ocultarla. */
  password?: boolean;
  inputStyle?: StyleProp<TextStyle>;
};

/** Campo de texto con etiqueta visible, ayuda y error accesibles (nemea-design §10). */
export function TextField({
  label,
  error,
  hint,
  password = false,
  inputStyle,
  ...inputProps
}: TextFieldProps) {
  const [revealed, setRevealed] = useState(false);
  const description = error ?? hint;

  return (
    <View style={styles.container}>
      <AppText variant="label" color="textMuted">
        {label}
      </AppText>
      <View style={[styles.inputRow, error ? styles.inputError : null]}>
        <TextInput
          accessibilityLabel={label}
          accessibilityHint={description}
          placeholderTextColor={colors.textMuted}
          selectionColor={colors.primary}
          secureTextEntry={password && !revealed}
          autoCorrect={false}
          {...inputProps}
          style={[styles.input, inputStyle]}
        />
        {password ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={revealed ? 'Ocultar contraseña' : 'Mostrar contraseña'}
            hitSlop={space[2]}
            onPress={() => setRevealed((value) => !value)}
            style={styles.reveal}
          >
            {revealed ? (
              <EyeOff size={iconSize.md} color={colors.textMuted} />
            ) : (
              <Eye size={iconSize.md} color={colors.textMuted} />
            )}
          </Pressable>
        ) : null}
      </View>
      {error ? (
        <View style={styles.message} accessibilityLiveRegion="polite">
          <CircleExclamationPoint size={iconSize.sm} color={colors.danger} />
          <AppText variant="label" color="danger" style={styles.messageText}>
            {error}
          </AppText>
        </View>
      ) : hint ? (
        <AppText variant="caption" color="textMuted">
          {hint}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: space[1] },
  inputRow: {
    flexDirection: 'row',
    alignItems: 'center',
    minHeight: sizes.inputHeight,
    borderRadius: radius.md,
    borderWidth: borderWidth.hairline,
    borderColor: colors.borderStrong,
    backgroundColor: colors.surface,
  },
  inputError: { borderColor: colors.danger, borderWidth: borderWidth.strong },
  input: {
    flex: 1,
    ...typography.body,
    color: colors.text,
    paddingHorizontal: space[4],
    minHeight: sizes.inputHeight,
  },
  reveal: { paddingHorizontal: space[3], minHeight: sizes.touchMin, justifyContent: 'center' },
  message: { flexDirection: 'row', alignItems: 'center', gap: space[1] },
  messageText: { flex: 1 },
});
