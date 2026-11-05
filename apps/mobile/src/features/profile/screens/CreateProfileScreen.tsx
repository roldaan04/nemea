import { zodResolver } from '@hookform/resolvers/zod';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';

import { signOut } from '@/features/auth/authService';
import { BirthDateField } from '@/features/auth/components/BirthDateField';
import { FormTextField } from '@/features/auth/components/FormTextField';
import { LegalConsentLabel } from '@/features/auth/components/LegalConsentLabel';
import { usePendingRegistration } from '@/features/auth/pendingRegistration';
import { CURRENT_TERMS_VERSION, toIsoDate } from '@/features/auth/policy';
import { isApiError } from '@/shared/api/errors';
import { APP_NAME } from '@/shared/brand';
import { AppText, Button, Checkbox, Screen } from '@/shared/components';
import { space } from '@/shared/theme';

import { useCreateProfile } from '../api';
import { UsernameField } from '../components/UsernameField';
import {
  createProfileSchema,
  DISPLAY_NAME_MAX_LENGTH,
  type CreateProfileValues,
} from '../validation';

/**
 * «Crea tu perfil» tras verificar el email. Envía también la fecha de nacimiento y los
 * consentimientos del registro (guardados solo en memoria). Si la app se cerró entre medias,
 * los pide de nuevo: la API valida edad y términos en cualquier caso.
 */
export function CreateProfileScreen() {
  const pending = usePendingRegistration((state) => state.pending);
  const clearPending = usePendingRegistration((state) => state.clear);
  const createProfile = useCreateProfile();
  const needsRegistrationData = pending === null;

  const { control, handleSubmit } = useForm<CreateProfileValues>({
    resolver: zodResolver(createProfileSchema(needsRegistrationData)),
    defaultValues: {
      username: '',
      displayName: '',
      birthDate: { day: '', month: '', year: '' },
      termsAccepted: false,
      marketingOptIn: false,
    },
  });

  const onSubmit = handleSubmit((values) => {
    const { day, month, year } = values.birthDate;
    createProfile.mutate(
      {
        username: values.username.trim().toLowerCase(),
        display_name: values.displayName.trim(),
        birth_date:
          pending?.birthDate ??
          toIsoDate({ day: Number(day), month: Number(month), year: Number(year) }),
        terms_version: CURRENT_TERMS_VERSION,
        terms_accepted: true,
        marketing_opt_in: pending?.marketingOptIn ?? values.marketingOptIn,
      },
      { onSuccess: () => clearPending() },
    );
  });

  const apiError = createProfile.error;
  const usernameError =
    isApiError(apiError) && apiError.code.startsWith('username_') ? apiError.message : undefined;
  const generalError = apiError && !usernameError ? apiError.message : undefined;

  return (
    <Screen title="Crea tu perfil" keyboardAware>
      <AppText color="textMuted">Así te verán en los rankings y en los retos.</AppText>
      <Controller
        control={control}
        name="username"
        render={({ field, fieldState }) => (
          <UsernameField
            value={field.value}
            onChange={field.onChange}
            error={fieldState.error?.message ?? usernameError}
          />
        )}
      />
      <FormTextField
        control={control}
        name="displayName"
        label="Nombre visible"
        maxLength={DISPLAY_NAME_MAX_LENGTH}
        autoComplete="name"
        hint="Puede ser tu nombre o un apodo. No tiene que ser único."
      />
      {needsRegistrationData ? (
        <View style={styles.group}>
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
        </View>
      ) : null}
      {generalError ? (
        <AppText color="danger" accessibilityRole="alert">
          {generalError}
        </AppText>
      ) : null}
      <Button label="Empezar" onPress={onSubmit} loading={createProfile.isPending} fullWidth />
      <Button
        label="Usar otra cuenta"
        variant="ghost"
        size="md"
        onPress={() => void signOut().catch(() => undefined)}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  group: { gap: space[4] },
});
