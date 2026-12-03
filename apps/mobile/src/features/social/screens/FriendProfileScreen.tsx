import { useLocalSearchParams, useRouter } from 'expo-router';
import { Ban, ChartColumn, Check, Star, Trophy, UserMinus, UserX, X } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { RecordsList } from '@/features/wallet/components/RecordsList';
import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import {
  AppText,
  Avatar,
  Button,
  EmptyState,
  ErrorState,
  Screen,
  SectionHeader,
  Skeleton,
  StatTile,
} from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import {
  useAcceptFriendRequest,
  useBlockUser,
  useDropFriendRequest,
  useFriendProfile,
  useRemoveFriend,
} from '../api';
import { confirmAction } from '../confirm';
import { useGoBack } from '../navigation';

/**
 * Perfil de un amigo, o de quien te ha pedido amistad (para decidir si aceptas): nivel, puntos y
 * récords validados; nunca vídeos (ADR 0008).
 */
export function FriendProfileScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const goBack = useGoBack();
  const router = useRouter();
  const profile = useFriendProfile(id);
  const remove = useRemoveFriend();
  const block = useBlockUser();
  const accept = useAcceptFriendRequest();
  const decline = useDropFriendRequest();

  if (profile.isPending) {
    return (
      <Screen onBack={goBack}>
        <View accessibilityLabel="Cargando perfil" style={styles.loading}>
          <Skeleton width={space[12] * 2} height={space[12] * 2} radius="full" />
          <Skeleton width="60%" height={space[8]} />
          <Skeleton width="100%" height={space[12] * 2} radius="lg" />
        </View>
      </Screen>
    );
  }
  if (isApiError(profile.error, 'not_friends')) {
    return (
      <Screen onBack={goBack}>
        <EmptyState
          icon={UserX}
          title="No podéis ver vuestros perfiles"
          message="Solo ves el perfil competitivo de tus amigos y de quien te pide amistad."
          action={{ label: 'Ver mis amigos', onPress: () => router.replace('/friends') }}
        />
      </Screen>
    );
  }
  if (failedWithoutData(profile) || !profile.data) {
    return (
      <Screen onBack={goBack}>
        <ErrorState
          message="No hemos podido cargar el perfil."
          onRetry={() => void profile.refetch()}
        />
      </Screen>
    );
  }

  const { user, level, season_points, all_time_points, records, relationship } = profile.data;
  const isRequest = relationship === 'incoming_request';
  const askRemove = () =>
    confirmAction({
      title: `¿Quitar a @${user.username}?`,
      message:
        'Dejaréis de veros en el ranking de amigos. Podéis volver a añadiros cuando queráis.',
      confirmLabel: 'Quitar',
      onConfirm: () => remove.mutate(user.user_id, { onSuccess: goBack }),
    });
  const askBlock = () =>
    confirmAction({
      title: `¿Bloquear a @${user.username}?`,
      message: isRequest
        ? 'Se descarta su solicitud y no podrá enviarte otras ni avisos.'
        : 'Dejaréis de ser amigos y no podrá enviarte solicitudes ni avisos.',
      confirmLabel: 'Bloquear',
      onConfirm: () => block.mutate(user.user_id, { onSuccess: goBack }),
    });

  return (
    <Screen
      onBack={goBack}
      refresh={{ refreshing: profile.isRefetching, onRefresh: () => void profile.refetch() }}
    >
      <View style={styles.header}>
        <Avatar name={user.display_name} size="lg" />
        <AppText variant="h1" accessibilityRole="header" style={styles.centered}>
          {user.display_name}
        </AppText>
        <AppText color="textMuted">@{user.username}</AppText>
        {isRequest ? (
          <AppText variant="label" color="primary" testID="incoming-request">
            Te ha pedido amistad. ¿Aceptas el reto?
          </AppText>
        ) : null}
      </View>
      <View style={styles.stats}>
        <StatTile icon={Star} iconColor="xp" value={formatNumber(level)} label="Nivel" />
        <StatTile
          icon={Trophy}
          iconColor="ranking"
          value={formatNumber(season_points)}
          label="Puntos del mes"
        />
        <StatTile
          icon={ChartColumn}
          iconColor="ranking"
          value={formatNumber(all_time_points)}
          label="Histórico"
        />
      </View>
      <SectionHeader title="Récords" />
      <RecordsList
        records={records}
        emptyText="Todavía no tiene récords validados. Buen momento para marcarle el camino."
      />
      <View style={styles.actions}>
        {isRequest ? (
          <>
            <Button
              label="Rechazar"
              icon={X}
              variant="ghost"
              onPress={() => decline.mutate(user.user_id, { onSuccess: goBack })}
              loading={decline.isPending}
            />
            <Button
              label="Aceptar"
              icon={Check}
              variant="secondary"
              onPress={() => accept.mutate(user.user_id)}
              loading={accept.isPending}
            />
          </>
        ) : (
          <Button
            label="Quitar amigo"
            icon={UserMinus}
            variant="ghost"
            onPress={askRemove}
            loading={remove.isPending}
          />
        )}
        <Button
          label="Bloquear"
          icon={Ban}
          variant="destructive"
          onPress={askBlock}
          loading={block.isPending}
        />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  loading: { alignItems: 'center', gap: space[4] },
  header: { alignItems: 'center', gap: space[1] },
  centered: { textAlign: 'center' },
  stats: { flexDirection: 'row', gap: space[2] },
  actions: { flexDirection: 'row', justifyContent: 'space-between', flexWrap: 'wrap' },
});
