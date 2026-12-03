import { UserPlus } from 'lucide-react-native';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, TextField } from '@/shared/components';
import { space } from '@/shared/theme';

import { useSendFriendRequest } from '../api';
import { errorMessage } from '../messages';

/** Añadir amigo por nombre de usuario EXACTO (no hay buscador, ADR 0008). */
export function AddFriendForm() {
  const [username, setUsername] = useState('');
  const send = useSendFriendRequest();
  const clean = username.trim().replace(/^@/, '');

  const submit = () => {
    if (!clean) return;
    send.mutate(clean, { onSuccess: () => setUsername('') });
  };

  let feedback: string | null = null;
  if (send.isError) feedback = errorMessage(send.error);
  else if (send.data?.status === 'accepted')
    feedback = `Ya sois amigos con @${send.data.user.username}.`;
  else if (send.data) feedback = `Solicitud enviada a @${send.data.user.username}.`;

  return (
    <View style={styles.form}>
      <TextField
        label="Añadir por nombre de usuario"
        placeholder="@usuario"
        value={username}
        onChangeText={(text) => {
          setUsername(text);
          if (send.data || send.error) send.reset();
        }}
        autoCapitalize="none"
        autoCorrect={false}
        returnKeyType="send"
        onSubmitEditing={submit}
        error={send.isError ? (feedback ?? undefined) : undefined}
      />
      {feedback && !send.isError ? (
        <AppText color="primary" accessibilityLiveRegion="polite">
          {feedback}
        </AppText>
      ) : null}
      <Button
        label="Enviar solicitud"
        icon={UserPlus}
        variant="secondary"
        onPress={submit}
        loading={send.isPending}
        disabled={!clean}
        fullWidth
      />
    </View>
  );
}

const styles = StyleSheet.create({
  form: { gap: space[2] },
});
