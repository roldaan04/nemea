import { zodResolver } from '@hookform/resolvers/zod';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';

import { AppText, Button, CodeField, Screen } from '@/shared/components';

import { updatePassword, verifyRecoveryCode } from '../authService';
import { FormTextField } from '../components/FormTextField';
import { authFailureMessage } from '../messages';
import { OTP_LENGTH, PASSWORD_MIN_LENGTH } from '../policy';
import { useSessionStore } from '../sessionStore';
import { resetPasswordSchema, type ResetPasswordValues } from '../validation';

/**
 * Código de recuperación + contraseña nueva. Validar el código abre una sesión temporal
 * (`recovering`): se mantiene aquí hasta guardar la contraseña; después se entra en la app.
 * Si el código ya se validó (o se llegó por el enlace de respaldo), solo se pide la contraseña.
 */
export function ResetPasswordScreen() {
  const router = useRouter();
  const { email } = useLocalSearchParams<{ email?: string }>();
  const recovering = useSessionStore((state) => state.recovering);
  const setRecovering = useSessionStore((state) => state.setRecovering);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const { control, handleSubmit, formState } = useForm<ResetPasswordValues>({
    resolver: zodResolver(resetPasswordSchema(!recovering)),
    defaultValues: { code: '', password: '', confirm: '' },
  });

  const onSubmit = handleSubmit(async (values) => {
    setSubmitError(null);
    try {
      if (!recovering) {
        if (!email) {
          setSubmitError('Falta tu email. Vuelve a pedir el código.');
          return;
        }
        await verifyRecoveryCode(email, values.code);
      }
      await updatePassword(values.password);
      setRecovering(false); // la navegación entra en la app
    } catch (error) {
      setSubmitError(authFailureMessage(error));
    }
  });

  return (
    <Screen title="Nueva contraseña" keyboardAware>
      {recovering ? (
        <AppText color="textMuted">Código verificado. Elige tu contraseña nueva.</AppText>
      ) : (
        <>
          <AppText color="textMuted">
            Escribe el código que te hemos enviado{email ? ` a ${email}` : ''} y tu contraseña
            nueva.
          </AppText>
          <Controller
            control={control}
            name="code"
            render={({ field, fieldState }) => (
              <CodeField
                value={field.value}
                onChange={field.onChange}
                length={OTP_LENGTH}
                error={fieldState.error?.message}
              />
            )}
          />
        </>
      )}
      <FormTextField
        control={control}
        name="password"
        label="Contraseña nueva"
        password
        autoComplete="new-password"
        textContentType="newPassword"
        hint={`Mínimo ${PASSWORD_MIN_LENGTH} caracteres, con letras y números.`}
      />
      <FormTextField
        control={control}
        name="confirm"
        label="Repite la contraseña"
        password
        autoComplete="new-password"
        textContentType="newPassword"
      />
      {submitError ? (
        <AppText color="danger" accessibilityRole="alert">
          {submitError}
        </AppText>
      ) : null}
      <Button
        label="Guardar contraseña"
        onPress={onSubmit}
        loading={formState.isSubmitting}
        fullWidth
      />
      {!recovering ? (
        <Button
          label="Pedir otro código"
          variant="ghost"
          size="md"
          onPress={() => router.replace('/forgot-password')}
        />
      ) : null}
    </Screen>
  );
}
