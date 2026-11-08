import { zodResolver } from '@hookform/resolvers/zod';
import { useRouter } from 'expo-router';
import { Controller, useForm } from 'react-hook-form';

import { FormTextField } from '@/features/auth/components/FormTextField';
import { USERNAME_CHANGE_COOLDOWN_DAYS } from '@/features/auth/policy';
import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import { APP_NAME } from '@/shared/brand';
import { AppText, Button, Checkbox, ErrorState, Screen } from '@/shared/components';
import { formatDayMonth } from '@/shared/util/date';

import { useMe, useUpdateProfile, type Me, type ProfileUpdate } from '../api';
import { UsernameField } from '../components/UsernameField';
import { DISPLAY_NAME_MAX_LENGTH, editProfileSchema, type EditProfileValues } from '../validation';

/** Edición del perfil propio. Solo se envían los campos cambiados (PATCH parcial). */
export function EditProfileScreen() {
  const me = useMe();
  if (failedWithoutData(me)) {
    return (
      <Screen title="Editar perfil">
        <ErrorState message={me.error?.message} onRetry={() => void me.refetch()} />
      </Screen>
    );
  }
  if (!me.data) return <Screen title="Editar perfil">{null}</Screen>;
  return <EditProfileForm profile={me.data} />;
}

function changedFields(profile: Me, values: EditProfileValues): ProfileUpdate {
  const update: ProfileUpdate = {};
  const username = values.username.trim().toLowerCase();
  const displayName = values.displayName.trim();
  if (username !== profile.username) update.username = username;
  if (displayName !== profile.display_name) update.display_name = displayName;
  if (values.marketingOptIn !== profile.marketing_opt_in) {
    update.marketing_opt_in = values.marketingOptIn;
  }
  return update;
}

function EditProfileForm({ profile }: { profile: Me }) {
  const router = useRouter();
  const updateProfile = useUpdateProfile();
  const lockedUntil = profile.username_change_available_at;
  const { control, handleSubmit, formState } = useForm<EditProfileValues>({
    resolver: zodResolver(editProfileSchema),
    defaultValues: {
      username: profile.username,
      displayName: profile.display_name,
      marketingOptIn: profile.marketing_opt_in,
    },
  });

  const onSubmit = handleSubmit((values) => {
    const update = changedFields(profile, values);
    if (Object.keys(update).length === 0) {
      router.back();
      return;
    }
    updateProfile.mutate(update, { onSuccess: () => router.back() });
  });

  const apiError = updateProfile.error;
  const usernameError =
    isApiError(apiError) && apiError.code.startsWith('username_') ? apiError.message : undefined;

  return (
    <Screen title="Editar perfil" keyboardAware>
      <Controller
        control={control}
        name="username"
        render={({ field, fieldState }) => (
          <UsernameField
            value={field.value}
            onChange={field.onChange}
            current={profile.username}
            editable={!lockedUntil}
            error={fieldState.error?.message ?? usernameError}
            hint={
              lockedUntil
                ? `Podrás volver a cambiarlo a partir del ${formatDayMonth(lockedUntil)}.`
                : `Puedes cambiarlo una vez cada ${USERNAME_CHANGE_COOLDOWN_DAYS} días.`
            }
          />
        )}
      />
      <FormTextField
        control={control}
        name="displayName"
        label="Nombre visible"
        maxLength={DISPLAY_NAME_MAX_LENGTH}
      />
      <Controller
        control={control}
        name="marketingOptIn"
        render={({ field }) => (
          <Checkbox
            checked={field.value}
            onChange={field.onChange}
            accessibilityLabel={`Recibir novedades y ofertas de ${APP_NAME}`}
          >
            <AppText variant="label">Recibir novedades y ofertas de {APP_NAME}.</AppText>
          </Checkbox>
        )}
      />
      {apiError && !usernameError ? (
        <AppText color="danger" accessibilityRole="alert">
          {apiError.message}
        </AppText>
      ) : null}
      <Button
        label="Guardar cambios"
        onPress={onSubmit}
        loading={updateProfile.isPending || formState.isSubmitting}
        fullWidth
      />
      <Button label="Cancelar" variant="ghost" size="md" onPress={() => router.back()} />
    </Screen>
  );
}
