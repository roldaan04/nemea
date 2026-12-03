import { Send } from 'lucide-react-native';
import { useState } from 'react';
import { ActivityIndicator, Modal, ScrollView, StyleSheet, View } from 'react-native';

import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import { AppText, Button, Checkbox, ErrorState } from '@/shared/components';
import { colors, radius, screenPadding, space } from '@/shared/theme';
import { pluralize } from '@/shared/util/format';

import { useFriends, useInviteToGroup } from '../api';
import type { Friend, GroupDetail } from '../types';

/** Tope de la API por envío (`GroupInvitesCreate.user_ids`). */
export const MAX_INVITES_PER_SEND = 50;

/** Amigos que aún no están en el grupo: los únicos a los que tiene sentido avisar. */
export function invitableFriends(friends: Friend[], group: GroupDetail): Friend[] {
  const members = new Set(group.members.map((member) => member.user.user_id));
  return friends.filter((friend) => !members.has(friend.user.user_id));
}

/**
 * Elegir amigos y avisarles para que entren al grupo. Cada uno recibe un aviso que abre la
 * vista previa con «Unirme»; quién vale y si ya tenía el aviso lo decide la API.
 */
export function InviteFriendsSheet({
  group,
  onClose,
}: {
  group: GroupDetail;
  onClose: () => void;
}) {
  const friends = useFriends();
  const invite = useInviteToGroup(group.id);
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set());

  const toggle = (userId: string, checked: boolean) =>
    setSelected((current) => {
      const next = new Set(current);
      if (checked && next.size < MAX_INVITES_PER_SEND) next.add(userId);
      else next.delete(userId);
      return next;
    });

  let body;
  if (friends.isPending) {
    body = <ActivityIndicator color={colors.primary} accessibilityLabel="Cargando tus amigos" />;
  } else if (failedWithoutData(friends) || !friends.data) {
    body = (
      <ErrorState
        message="No hemos podido cargar tus amigos."
        onRetry={() => void friends.refetch()}
      />
    );
  } else if (invite.isSuccess) {
    const count = invite.data.invited.length;
    body = (
      <AppText accessibilityLiveRegion="polite">
        {count > 0
          ? `Aviso enviado a ${pluralize(count, 'amigo', 'amigos')}. Les llegará con un botón para unirse.`
          : 'Ya tenían tu aviso con el código actual. No les enviamos otro.'}
      </AppText>
    );
  } else {
    const candidates = invitableFriends(friends.data, group);
    body =
      candidates.length === 0 ? (
        <AppText color="textMuted">
          {friends.data.length === 0
            ? 'Aún no tienes amigos. Añádelos desde la pestaña Amigos o comparte el código.'
            : 'Todos tus amigos ya están en el grupo.'}
        </AppText>
      ) : (
        <ScrollView style={styles.list} contentContainerStyle={styles.listContent}>
          {candidates.map(({ user }) => (
            <Checkbox
              key={user.user_id}
              checked={selected.has(user.user_id)}
              onChange={(checked) => toggle(user.user_id, checked)}
              accessibilityLabel={`${user.display_name}, @${user.username}`}
            >
              <AppText variant="bodyStrong">{user.display_name}</AppText>
              <AppText variant="caption" color="textMuted">
                @{user.username}
              </AppText>
            </Checkbox>
          ))}
        </ScrollView>
      );
  }

  const canSend = !invite.isSuccess && selected.size > 0;
  return (
    <Modal visible transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet} accessibilityViewIsModal>
          <AppText variant="h2" accessibilityRole="header">
            Invitar amigos
          </AppText>
          <AppText color="textMuted">{`Les avisamos para que entren en «${group.name}».`}</AppText>
          {body}
          {invite.isError ? (
            <AppText color="danger" accessibilityLiveRegion="polite">
              {isApiError(invite.error)
                ? invite.error.message
                : 'No hemos podido enviar los avisos. Inténtalo de nuevo.'}
            </AppText>
          ) : null}
          {canSend ? (
            <Button
              label={`Invitar a ${pluralize(selected.size, 'amigo', 'amigos')}`}
              icon={Send}
              onPress={() => invite.mutate([...selected])}
              loading={invite.isPending}
              fullWidth
            />
          ) : null}
          <Button label={invite.isSuccess ? 'Hecho' : 'Cerrar'} variant="ghost" onPress={onClose} />
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    justifyContent: 'center',
    padding: screenPadding,
    backgroundColor: colors.overlay,
  },
  sheet: {
    maxHeight: '85%',
    gap: space[3],
    padding: space[5],
    borderRadius: radius.hero,
    backgroundColor: colors.surfaceRaised,
  },
  list: { flexGrow: 0 },
  listContent: { gap: space[1] },
});
