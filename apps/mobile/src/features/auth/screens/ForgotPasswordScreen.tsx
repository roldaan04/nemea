import { zodResolver } from '@hookform/resolvers/zod';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';

import { AppText, Button, Screen } from '@/shared/components';

import { requestPasswordReset } from '../authService';
import { FormTextField } from '../components/FormTextField';
import { authFailureMessage } from '../messages';
import { emailSchema } from '../validation';

const schema = z.object({ email: emailSchema });
type Values = z.input<typeof schema>;

/** Pide el código de recuperación. La respuesta es la misma exista o no la cuenta. */
export function ForgotPasswordScreen() {
  const router = useRouter();
  const [submitError, setSubmitError] = useState<string | null>(null);
  const { control, handleSubmit, formState } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { email: '' },
  });

  const onSubmit = handleSubmit(async (values) => {
    setSubmitError(null);
    const email = String(values.email).trim().toLowerCase();
    try {
      await requestPasswordReset(email);
    } catch (error) {
      setSubmitError(authFailureMessage(error));
      return;
    }
    router.push({ pathname: '/reset-password', params: { email } });
  });

  return (
    <Screen title="Recupera tu contraseña" keyboardAware>
      <AppText color="textMuted">
        Escribe tu email. Si tienes cuenta, te enviaremos un código para elegir una contraseña
        nueva.
      </AppText>
      <FormTextField
        control={control}
        name="email"
        label="Email"
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
        textContentType="emailAddress"
      />
      {submitError ? (
        <AppText color="danger" accessibilityRole="alert">
          {submitError}
        </AppText>
      ) : null}
      <Button label="Enviar código" onPress={onSubmit} loading={formState.isSubmitting} fullWidth />
      <Button label="Volver" variant="ghost" size="md" onPress={() => router.back()} />
    </Screen>
  );
}
