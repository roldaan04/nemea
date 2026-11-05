import { zodResolver } from '@hookform/resolvers/zod';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';

import { APP_NAME } from '@/shared/brand';
import { AppText, Button, Checkbox, Screen } from '@/shared/components';
import { space } from '@/shared/theme';

import { signUp } from '../authService';
import { BirthDateField } from '../components/BirthDateField';
import { FormTextField } from '../components/FormTextField';
import { LegalConsentLabel } from '../components/LegalConsentLabel';
import { authFailureMessage } from '../messages';
import { usePendingRegistration } from '../pendingRegistration';
import { PASSWORD_MIN_LENGTH, toIsoDate } from '../policy';
import { signUpSchema, type SignUpValues } from '../validation';

const DEFAULTS: SignUpValues = {
  email: '',
  password: '',
  birthDate: { day: '', month: '', year: '' },
  // RGPD: ninguna casilla premarcada.
  termsAccepted: false,
  marketingOptIn: false,
};

/**
 * Registro: email, contraseña, fecha de nacimiento (edad mínima, se bloquea ANTES de crear la
 * cuenta) y consentimientos. Tras enviar, el mensaje es el mismo exista o no el email.
 */
export function SignUpScreen() {
  const router = useRouter();
  const setPending = usePendingRegistration((state) => state.setPending);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const { control, handleSubmit, formState } = useForm<SignUpValues>({
    resolver: zodResolver(signUpSchema),
    defaultValues: DEFAULTS,
  });

  const onSubmit = handleSubmit(async (values) => {
    setSubmitError(null);
    const email = String(values.email).trim().toLowerCase();
    try {
      await signUp(email, values.password);
    } catch (error) {
      setSubmitError(authFailureMessage(error));
      return;
    }
    const { day, month, year } = values.birthDate;
    setPending({
      email,
      birthDate: toIsoDate({ day: Number(day), month: Number(month), year: Number(year) }),
      termsAccepted: true,
      marketingOptIn: values.marketingOptIn,
    });
    router.push({ pathname: '/verify-email', params: { email } });
  });

  return (
    <Screen title="Crea tu cuenta" keyboardAware>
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
        autoComplete="new-password"
        textContentType="newPassword"
        hint={`Mínimo ${PASSWORD_MIN_LENGTH} caracteres, con letras y números.`}
      />
      <Controller
        control={control}
        name="birthDate"
        render={({ field, fieldState }) => (
          <BirthDateField
            value={field.value}
            onChange={field.onChange}
            error={fieldState.error?.message ?? fieldState.error?.root?.message}
          />
        )}
      />
      <Controller
        control={control}
        name="termsAccepted"
        render={({ field, fieldState }) => (
          <Checkbox
            checked={field.value}
            onChange={field.onChange}
            accessibilityLabel="Acepto los Términos y la Política de privacidad"
            error={fieldState.error?.message}
          >
            <LegalConsentLabel />
          </Checkbox>
        )}
      />
      <Controller
        control={control}
        name="marketingOptIn"
        render={({ field }) => (
          <Checkbox
            checked={field.value}
            onChange={field.onChange}
            accessibilityLabel={`Quiero recibir novedades y ofertas de ${APP_NAME} (opcional)`}
          >
            <AppText variant="label">
              Quiero recibir novedades y ofertas de {APP_NAME} (opcional).
            </AppText>
          </Checkbox>
        )}
      />
      {submitError ? (
        <AppText color="danger" accessibilityRole="alert">
          {submitError}
        </AppText>
      ) : null}
      <Button label="Crear cuenta" onPress={onSubmit} loading={formState.isSubmitting} fullWidth />
      <View style={styles.footer}>
        <AppText variant="label" color="textMuted">
          ¿Ya tienes cuenta?
        </AppText>
        <Button
          label="Inicia sesión"
          variant="ghost"
          size="md"
          onPress={() => router.replace('/sign-in')}
        />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  footer: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: space[1] },
});
