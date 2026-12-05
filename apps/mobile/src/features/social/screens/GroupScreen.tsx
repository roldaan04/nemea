import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import {
  AppText,
  Button,
  EmptyState,
  ErrorState,
  Screen,
  SectionHeader,
  SegmentedTabs,
  Skeleton,
} from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import {
  useDeleteGroup,
  useGroup,
  useGroupRanking,
  useLeaveGroup,
  useRemoveGroupMember,
  useRotateGroupCode,
} from '../api';
import { CircleRanking, type CircleRankingState } from '../components/CircleRanking';
import { InviteCard } from '../components/InviteCard';
import { InviteFriendsSheet } from '../components/InviteFriendsSheet';
import { UserRow } from '../components/UserRow';
import { confirmAction } from '../confirm';
import { groupInviteMessage } from '../links';
import { useGoBack } from '../navigation';
import { copyText, shareText } from '../share';
import type { CircleScope, GroupDetail } from '../types';

const SCOPES = [
  { key: 'season', label: 'Mensual' },
  { key: 'all_time', label: 'Histórico' },
] as const;

/** Grupo privado: ranking interno (R28), invitación y miembros. */
export function GroupScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const goBack = useGoBack('/friends?tab=groups');
  const router = useRouter();
  const group = useGroup(id);

  if (group.isPending) {
    return (
      <Screen onBack={goBack}>
        <View accessibilityLabel="Cargando grupo" style={styles.loading}>
          <Skeleton width="70%" height={space[8]} />
          <Skeleton width="100%" height={space[12] * 3} radius="lg" />
        </View>
      </Screen>
    );
  }
  if (isApiError(group.error, 'group_not_found')) {
    return (
      <Screen onBack={goBack}>
        <EmptyState
          icon="group"
          title="Este grupo ya no está"
          message="Puede que te hayan expulsado o que se haya borrado."
          action={{ label: 'Ver mis grupos', onPress: () => router.replace('/friends?tab=groups') }}
        />
      </Screen>
    );
  }
  if (failedWithoutData(group) || !group.data) {
    return (
      <Screen onBack={goBack}>
        <ErrorState
          message="No hemos podido cargar el grupo."
          onRetry={() => void group.refetch()}
        />
      </Screen>
    );
  }
  return <GroupContent group={group.data} onBack={goBack} onRefresh={() => void group.refetch()} />;
}

function GroupContent({
  group,
  onBack,
  onRefresh,
}: {
  group: GroupDetail;
  onBack: () => void;
  onRefresh: () => void;
}) {
  const router = useRouter();
  const [scope, setScope] = useState<CircleScope>('season');
  const [inviting, setInviting] = useState(false);
  const ranking = useGroupRanking(group.id, scope);
  const rotate = useRotateGroupCode(group.id);
  const kick = useRemoveGroupMember(group.id);
  const leave = useLeaveGroup();
  const remove = useDeleteGroup();

  let rankingState: CircleRankingState;
  if (failedWithoutData(ranking)) rankingState = { status: 'error' };
  else if (!ranking.data) rankingState = { status: 'loading' };
  else rankingState = { status: 'success', ranking: ranking.data };

  const askLeave = () =>
    confirmAction({
      title: `¿Salir de «${group.name}»?`,
      message: group.is_owner
        ? 'El grupo pasará al miembro más antiguo. Podrás volver con el código.'
        : 'Podrás volver con el código.',
      confirmLabel: 'Salir',
      onConfirm: () => leave.mutate(group.id, { onSuccess: onBack }),
    });
  const askDelete = () =>
    confirmAction({
      title: `¿Borrar «${group.name}»?`,
      message: 'Se borra para todos. Los puntos de cada uno no cambian.',
      confirmLabel: 'Borrar grupo',
      onConfirm: () => remove.mutate(group.id, { onSuccess: onBack }),
    });

  return (
    <Screen
      title={group.name}
      onBack={onBack}
      refresh={{
        refreshing: ranking.isRefetching,
        onRefresh: () => {
          onRefresh();
          void ranking.refetch();
        },
      }}
    >
      <AppText color="textMuted">
        {formatNumber(group.member_count)} de {formatNumber(group.max_members)} miembros
      </AppText>
      <SegmentedTabs
        options={SCOPES}
        selectedKey={scope}
        onChange={setScope}
        accessibilityLabel="Periodo del ranking"
      />
      <CircleRanking
        state={rankingState}
        onRetry={() => void ranking.refetch()}
        onOpenPlayer={(username) =>
          router.push({ pathname: '/players/[username]', params: { username } })
        }
      />
      <InviteCard
        title="Invita al grupo"
        message="Comparte el enlace o el código: quien lo use entra directamente."
        code={group.invite_code}
        onShare={() =>
          void shareText(
            groupInviteMessage(group.name, group.invite_code, group.invite_path),
          ).catch(() => undefined)
        }
        onCopy={() => copyText(group.invite_code)}
        onRotate={group.is_owner ? () => rotate.mutate() : undefined}
        rotating={rotate.isPending}
      />
      <Button
        label="Invitar amigos"
        icon="addFriend"
        variant="secondary"
        onPress={() => setInviting(true)}
        fullWidth
      />
      <SectionHeader title="Miembros" />
      <View style={styles.list}>
        {group.members.map((member) => (
          <UserRow
            key={member.user.user_id}
            user={member.user}
            detail={member.is_owner ? `@${member.user.username} · creó el grupo` : undefined}
            onPress={() =>
              router.push({ pathname: '/users/[id]', params: { id: member.user.user_id } })
            }
            actions={
              group.is_owner && !member.is_owner ? (
                <Button
                  label="Expulsar"
                  icon="removeFriend"
                  variant="ghost"
                  onPress={() =>
                    confirmAction({
                      title: `¿Expulsar a @${member.user.username}?`,
                      message: 'Podría volver con el código: genera uno nuevo si no quieres.',
                      confirmLabel: 'Expulsar',
                      onConfirm: () => kick.mutate(member.user.user_id),
                    })
                  }
                />
              ) : undefined
            }
          />
        ))}
      </View>
      <View style={styles.actions}>
        <Button label="Salir del grupo" icon="logOut" variant="ghost" onPress={askLeave} />
        {group.is_owner ? (
          <Button label="Borrar grupo" icon="delete" variant="destructive" onPress={askDelete} />
        ) : null}
      </View>
      {inviting ? <InviteFriendsSheet group={group} onClose={() => setInviting(false)} /> : null}
    </Screen>
  );
}

const styles = StyleSheet.create({
  loading: { gap: space[4] },
  list: { gap: space[2] },
  actions: { flexDirection: 'row', justifyContent: 'space-between', flexWrap: 'wrap' },
});
