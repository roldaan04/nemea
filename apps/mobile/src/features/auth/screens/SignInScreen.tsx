import { zodResolver } from '@hookform/resolvers/zod';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, Screen } from '@/shared/components';
import { space } from '@/shared/theme';

import { AuthFailure, resendSignupCode, signIn } from '../authService';
import { FormTextField } from '../components/FormTextField';
import { authFailureMessage } from '../messages';
import { signInSchema, type SignInValues } from '../validation';

/** Inicio de sesión con email y contraseña. Error único y genérico ante credenciales malas. */
export function SignInScreen() {
  const router = useRouter();
  const [submitError, setSubmitError] = useState<string | null>(null);
  const { control, handleSubmit, formState } = useForm<SignInValues>({
    resolver: zodResolver(signInSchema),
    defaultValues: { email: '', password: '' },
  });

  const onSubmit = handleSubmit(async (values) => {
    setSubmitError(null);
    const email = String(values.email).trim().toLowerCase();
    try {
      await signIn(email, values.password);
    } catch (error) {
      if (error instanceof AuthFailure && error.code === 'email_not_confirmed') {
        // Solo llega aquí con la contraseña correcta: reenviar el código no revela nada.
        await resendSignupCode(email).catch(() => undefined);
        router.push({ pathname: '/verify-email', params: { email } });
        return;
      }
      setSubmitError(authFailureMessage(error));
    }
  });

  return (
    <Screen title="Inicia sesión" keyboardAware>
      <FormTextField
        control={control}
        name="email"
        label="Email"
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
        textContentType="emailAddress"
      />
      <FormTextField
        control={control}
        name="password"
        label="Contraseña"
        password
        autoComplete="current-password"
        textContentType="password"
      />
      {submitError ? (
        <AppText color="danger" accessibilityRole="alert">
          {submitError}
        </AppText>
      ) : null}
      <Button label="Entrar" onPress={onSubmit} loading={formState.isSubmitting} fullWidth />
      <Button
        label="¿Has olvidado tu contraseña?"
        variant="ghost"
        size="md"
        onPress={() => router.push('/forgot-password')}
      />
      <View style={styles.footer}>
        <AppText variant="label" color="textMuted">
          ¿No tienes cuenta?
        </AppText>
        <Button
          label="Créala"
          variant="ghost"
          size="md"
          onPress={() => router.replace('/sign-up')}
        />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  footer: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: space[1] },
});
