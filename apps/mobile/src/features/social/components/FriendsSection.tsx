import { useRouter } from 'expo-router';
import { Ban, Users } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { failedWithoutData } from '@/shared/api/queryState';
import { Button, EmptyState, ErrorState, SectionHeader, Skeleton } from '@/shared/components';
import { space } from '@/shared/theme';
import { pluralize } from '@/shared/util/format';

import { useFriendRequests, useFriends, useInviteCode, useRotateInviteCode } from '../api';
import { friendInviteMessage } from '../links';
import { copyText, shareText } from '../share';

import { AddFriendForm } from './AddFriendForm';
import { InviteCard } from './InviteCard';
import { RequestsSection } from './RequestsSection';
import { UserRow } from './UserRow';

/** Segmento «Amigos»: invitación, añadir, solicitudes y lista (pantallas.md §7). */
export function FriendsSection() {
  const router = useRouter();
  const friends = useFriends();
  const requests = useFriendRequests();
  const invite = useInviteCode();
  const rotate = useRotateInviteCode();

  return (
    <View style={styles.section}>
      {invite.data ? (
        <InviteCard
          title="Reta a tus amigos"
          message="Quien abra tu enlace o escriba tu código queda como amigo tuyo."
          code={invite.data.code}
          onShare={() =>
            void shareText(friendInviteMessage(invite.data.code, invite.data.path)).catch(
              () => undefined,
            )
          }
          onCopy={() => copyText(invite.data.code)}
          onRotate={() => rotate.mutate()}
          rotating={rotate.isPending}
        />
      ) : null}
      <AddFriendForm />
      {requests.data ? (
        <RequestsSection
          requests={requests.data}
          onOpen={(id) => router.push({ pathname: '/users/[id]', params: { id } })}
        />
      ) : null}
      <FriendList
        state={friends}
        onOpen={(id) => router.push({ pathname: '/users/[id]', params: { id } })}
      />
      <Button
        label="Usuarios bloqueados"
        icon={Ban}
        variant="ghost"
        onPress={() => router.push('/blocks')}
      />
    </View>
  );
}

function FriendList({
  state,
  onOpen,
}: {
  state: ReturnType<typeof useFriends>;
  onOpen: (id: string) => void;
}) {
  if (state.isPending) {
    return (
      <View accessibilityLabel="Cargando amigos" style={styles.list}>
        <Skeleton width="100%" height={space[12]} radius="lg" />
        <Skeleton width="100%" height={space[12]} radius="lg" />
      </View>
    );
  }
  if (failedWithoutData(state) || !state.data) {
    return (
      <ErrorState
        message="No hemos podido cargar tus amigos."
        onRetry={() => void state.refetch()}
      />
    );
  }
  if (state.data.length === 0) {
    return (
      <EmptyState
        icon={Users}
        title="Aún compites en solitario"
        message="Comparte tu invitación: con amigos, cada punto de Liga se nota más."
      />
    );
  }
  return (
    <View style={styles.list}>
      <SectionHeader title={pluralize(state.data.length, 'amigo', 'amigos')} />
      {state.data.map((friend) => (
        <UserRow
          key={friend.user.user_id}
          user={friend.user}
          detail={`@${friend.user.username} · nivel ${friend.level}`}
          onPress={() => onOpen(friend.user.user_id)}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[5] },
  list: { gap: space[2] },
});
