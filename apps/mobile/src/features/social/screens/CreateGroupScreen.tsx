import { useRouter } from 'expo-router';
import { useState } from 'react';

import { AppText, Button, Screen, TextField } from '@/shared/components';

import { useCreateGroup } from '../api';
import { errorMessage } from '../messages';
import { useGoBack } from '../navigation';

const NAME_MIN = 3;
const NAME_MAX = 40;

/** Crear un grupo privado. Los límites los valida el backend; aquí solo se guía (UX). */
export function CreateGroupScreen() {
  const router = useRouter();
  const goBack = useGoBack('/friends?tab=groups');
  const create = useCreateGroup();
  const [name, setName] = useState('');
  const length = name.trim().length;
  const valid = length >= NAME_MIN && length <= NAME_MAX;

  const submit = () => {
    if (!valid) return;
    create.mutate(name, {
      onSuccess: (group) => router.replace({ pathname: '/groups/[id]', params: { id: group.id } }),
    });
  };

  return (
    <Screen title="Nuevo grupo" onBack={goBack} keyboardAware>
      <AppText color="textMuted">
        Tu equipo, tu clase o tu cuadrilla: un ranking solo para vosotros con los mismos puntos de
        Liga. Sin chat, solo competición.
      </AppText>
      <TextField
        label="Nombre del grupo"
        placeholder="Los del parque"
        value={name}
        onChangeText={(text) => {
          setName(text);
          if (create.isError) create.reset();
        }}
        maxLength={NAME_MAX}
        returnKeyType="done"
        onSubmitEditing={submit}
        hint={`Entre ${NAME_MIN} y ${NAME_MAX} caracteres.`}
        error={create.isError ? errorMessage(create.error) : undefined}
      />
      <Button
        label="Crear grupo"
        onPress={submit}
        loading={create.isPending}
        disabled={!valid}
        fullWidth
      />
    </Screen>
  );
}
