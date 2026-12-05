import { useLocalSearchParams, useRouter } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { ordinal, streakLabel } from '@/features/ranking/format';
import { ScoreBreakdown } from '@/features/ranking/components/ScoreBreakdown';
import { SeasonHistoryList } from '@/features/ranking/components/SeasonHistoryList';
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
  StatBadge,
  StatTile,
} from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import {
  useAcceptFriendRequest,
  useBlockUser,
  useDropFriendRequest,
  usePlayerProfile,
  useRemoveFriend,
  type PlayerRef,
} from '../api';
import { InPlayList } from '../components/InPlayList';
import { confirmAction } from '../confirm';
import { useGoBack } from '../navigation';
import type { PlayerProfile } from '../types';

const RELATIONSHIP_NOTE: Partial<Record<PlayerProfile['relationship'], string>> = {
  group_mate: 'Compartís grupo',
  incoming_request: 'Te ha pedido amistad. ¿Aceptas el reto?',
};

/**
 * Perfil competitivo de cualquier jugador (ADR 0011): nivel, puntos y puesto del mes, de dónde
 * salen (reto, marca validada, puesto) y récords. Lo que juega esta semana, solo si es de tu
 * círculo. Se abre por id (`/users/[id]`: amigos, grupos, avisos) o por usuario
 * (`/players/[username]`: rankings). Nunca vídeos.
 */
export function PlayerProfileScreen() {
  const { id, username } = useLocalSearchParams<{ id?: string; username?: string }>();
  const ref: PlayerRef | null = id ? { userId: id } : username ? { username } : null;
  const goBack = useGoBack('/ranking');
  const router = useRouter();
  const profile = usePlayerProfile(ref);

  if (isApiError(profile.error, 'user_not_found')) {
    return (
      <Screen onBack={goBack}>
        <EmptyState
          icon="notFound"
          title="No encontramos a este jugador"
          message="Puede que haya cambiado su nombre de usuario o que ya no esté en la app."
          action={{ label: 'Ver ranking', onPress: () => router.replace('/ranking') }}
        />
      </Screen>
    );
  }
  if (failedWithoutData(profile)) {
    return (
      <Screen onBack={goBack}>
        <ErrorState
          message="No hemos podido cargar el perfil."
          onRetry={() => void profile.refetch()}
        />
      </Screen>
    );
  }
  if (!profile.data) {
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

  const data = profile.data;
  const isMe = data.relationship === 'me';
  const note = RELATIONSHIP_NOTE[data.relationship];
  return (
    <Screen
      onBack={goBack}
      refresh={{ refreshing: profile.isRefetching, onRefresh: () => void profile.refetch() }}
    >
      <View style={styles.header}>
        <Avatar name={data.user.display_name} size="lg" />
        <AppText variant="h1" accessibilityRole="header" style={styles.centered}>
          {data.user.display_name}
        </AppText>
        <AppText color="textMuted">@{data.user.username}</AppText>
        {note ? (
          <AppText variant="label" color="primary" testID="relationship-note">
            {note}
          </AppText>
        ) : null}
      </View>
      <View style={styles.stats}>
        <StatTile icon="xp" iconColor="xp" value={formatNumber(data.level)} label="Nivel" />
        <StatTile
          icon="trophy"
          iconColor="ranking"
          value={formatNumber(data.season_points)}
          label={data.season_rank ? `Mes · ${ordinal(data.season_rank)}` : 'Puntos del mes'}
          accessibilityLabel={
            data.season_rank
              ? `${formatNumber(data.season_points)} puntos este mes, puesto ${formatNumber(data.season_rank)}`
              : `${formatNumber(data.season_points)} puntos este mes`
          }
        />
        <StatTile
          icon="stats"
          iconColor="ranking"
          value={formatNumber(data.all_time_points)}
          label="Histórico"
        />
      </View>

      <View style={styles.badges}>
        <StatBadge
          icon="streak"
          tint="ranking"
          value={streakLabel(data.streak.current_weeks)}
          label="de Liga seguidas"
          accessibilityLabel={`Racha: ${streakLabel(data.streak.current_weeks)} de Liga seguidas. Mejor racha: ${streakLabel(data.streak.best_weeks)}`}
        />
        {data.streak.best_weeks > data.streak.current_weeks ? (
          <StatBadge
            icon="record"
            tint="ranking"
            value={streakLabel(data.streak.best_weeks)}
            label="mejor racha"
          />
        ) : null}
      </View>

      <SectionHeader title="Puntos" />
      <ScoreBreakdown
        items={data.season_scores}
        currentWeek={data.league_week_start}
        emptyText={
          isMe
            ? 'Este mes aún no has puntuado. Tus retos de Liga validados aparecerán aquí.'
            : 'Este mes aún no ha puntuado en Liga.'
        }
        onOpenChallenge={(challengeId) =>
          router.push({ pathname: '/challenges/[id]', params: { id: challengeId } })
        }
      />

      {data.in_play ? (
        <>
          <SectionHeader title="En juego esta semana" />
          <InPlayList
            items={data.in_play}
            emptyText={
              isMe ? 'Esta semana aún no has empezado ningún reto.' : 'Esta semana aún no juega.'
            }
          />
        </>
      ) : null}

      <SectionHeader title="Temporadas" />
      <SeasonHistoryList
        items={data.season_history}
        emptyText={
          isMe
            ? 'Cuando cierre tu primera temporada, verás aquí tu puesto final.'
            : 'Aún no ha cerrado ninguna temporada en el ranking.'
        }
      />

      <SectionHeader title="Récords" />
      <RecordsList
        records={data.records}
        emptyText="Todavía no tiene récords validados. Buen momento para marcarle el camino."
      />
      <ProfileActions profile={data} onDone={goBack} />
    </Screen>
  );
}

/**
 * Acciones según la relación: amigo (quitar, bloquear) o solicitud recibida (aceptar, rechazar,
 * bloquear). Con desconocidos y compañeros de grupo, solo lectura (decisión del 2026-12-05).
 */
function ProfileActions({ profile, onDone }: { profile: PlayerProfile; onDone: () => void }) {
  const remove = useRemoveFriend();
  const block = useBlockUser();
  const accept = useAcceptFriendRequest();
  const decline = useDropFriendRequest();
  const { user, relationship } = profile;
  const userId = user.user_id;
  if (!userId || (relationship !== 'friend' && relationship !== 'incoming_request')) return null;

  const isRequest = relationship === 'incoming_request';
  const askRemove = () =>
    confirmAction({
      title: `¿Quitar a @${user.username}?`,
      message:
        'Dejaréis de veros en el ranking de amigos. Podéis volver a añadiros cuando queráis.',
      confirmLabel: 'Quitar',
      onConfirm: () => remove.mutate(userId, { onSuccess: onDone }),
    });
  const askBlock = () =>
    confirmAction({
      title: `¿Bloquear a @${user.username}?`,
      message: isRequest
        ? 'Se descarta su solicitud y no podrá enviarte otras ni avisos.'
        : 'Dejaréis de ser amigos y no podrá enviarte solicitudes ni avisos.',
      confirmLabel: 'Bloquear',
      onConfirm: () => block.mutate(userId, { onSuccess: onDone }),
    });

  return (
    <View style={styles.actions}>
      {isRequest ? (
        <>
          <Button
            label="Rechazar"
            icon="close"
            variant="ghost"
            onPress={() => decline.mutate(userId, { onSuccess: onDone })}
            loading={decline.isPending}
          />
          <Button
            label="Aceptar"
            icon="check"
            variant="secondary"
            onPress={() => accept.mutate(userId)}
            loading={accept.isPending}
          />
        </>
      ) : (
        <Button
          label="Quitar amigo"
          icon="removeFriend"
          variant="ghost"
          onPress={askRemove}
          loading={remove.isPending}
        />
      )}
      <Button
        label="Bloquear"
        icon="block"
        variant="destructive"
        onPress={askBlock}
        loading={block.isPending}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  loading: { alignItems: 'center', gap: space[4] },
  header: { alignItems: 'center', gap: space[1] },
  centered: { textAlign: 'center' },
  stats: { flexDirection: 'row', gap: space[2] },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: space[2] },
  actions: { flexDirection: 'row', justifyContent: 'space-between', flexWrap: 'wrap' },
});
