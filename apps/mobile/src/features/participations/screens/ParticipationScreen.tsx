import { useLocalSearchParams, useRouter } from 'expo-router';
import { ArrowLeft, Medal, Repeat, SearchX, Share2, Trophy } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useMe } from '@/features/profile/api';
import { ShareResultSheet } from '@/features/share/ShareResultSheet';
import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import {
  AppText,
  Button,
  Chip,
  EmptyState,
  ErrorState,
  Skeleton,
  StatTile,
} from '@/shared/components';
import { colors, iconSize, radius, screenPadding, sizes, space, typography } from '@/shared/theme';
import { formatWeekday } from '@/shared/util/date';
import { formatNumber } from '@/shared/util/format';
import { isUuid } from '@/shared/util/uuid';

import { useParticipation } from '../api';
import { AttemptActions } from '../components/AttemptActions';
import { ParticipationRewards } from '../components/ParticipationRewards';
import {
  attemptOutcomeLabel,
  attemptsUsedLabel,
  formatResult,
  leagueStandingLabel,
  participationStateLabel,
} from '../format';
import type { Participation } from '../types';

export const PARTICIPATION_NOT_FOUND = 'participation_not_found';

/**
 * Participación propia (`/participations/[id]`): estado, intentos con su validación, mejor
 * resultado validado y la acción para empezar o continuar un intento.
 */
export function ParticipationScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const validId = isUuid(id);
  const participation = useParticipation(id, { enabled: validId });
  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/challenges'));

  if (validId && participation.isPending) return <ParticipationSkeleton />;
  if (!validId || failedWithoutData(participation) || !participation.data) {
    return (
      <SafeAreaView edges={['top']} style={styles.screen}>
        {!validId || isApiError(participation.error, PARTICIPATION_NOT_FOUND) ? (
          <EmptyState
            icon={SearchX}
            title="No encontramos esta participación"
            message="Puede que el enlace no sea tuyo o ya no exista."
            action={{ label: 'Ver retos', onPress: () => router.replace('/challenges') }}
          />
        ) : (
          <ErrorState
            message="No hemos podido cargar tu reto. Comprueba tu conexión y vuelve a intentarlo."
            onRetry={() => void participation.refetch()}
          />
        )}
      </SafeAreaView>
    );
  }
  return <ParticipationView participation={participation.data} onBack={goBack} />;
}

function ParticipationView({
  participation,
  onBack,
}: {
  participation: Participation;
  onBack: () => void;
}) {
  const { challenge } = participation;
  const me = useMe().data;
  const [sharing, setSharing] = useState(false);
  const best =
    participation.best_result === null
      ? '—'
      : formatResult(participation.best_result, participation.metric_kind, challenge.unit_label);
  // R29: solo un resultado VALIDADO se convierte en pieza compartible.
  const shareable = participation.best_result !== null && me !== undefined;

  return (
    <SafeAreaView edges={['top', 'bottom']} style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Volver"
          onPress={onBack}
          style={styles.back}
        >
          <ArrowLeft size={iconSize.lg} color={colors.text} />
        </Pressable>
        <Chip kind={participation.mode === 'league' ? 'league' : 'free'} />
        <AppText variant="h1" accessibilityRole="header">
          {challenge.title}
        </AppText>
        <AppText variant="label" color="textMuted">
          {participationStateLabel(participation.state)}
          {participation.closes_at && participation.state === 'active'
            ? ` · La semana de Liga se cierra el ${formatWeekday(participation.closes_at)}`
            : ''}
        </AppText>
        <View style={styles.tiles}>
          <StatTile
            icon={Repeat}
            iconColor="text"
            value={attemptsUsedLabel(participation)}
            label="Intentos"
            accessibilityLabel={`Intentos usados: ${participation.attempts_used} de ${participation.max_attempts}`}
          />
          <StatTile
            icon={Trophy}
            iconColor="ranking"
            value={best}
            label="Mejor validado"
            accessibilityLabel={`Mejor resultado validado: ${best === '—' ? 'ninguno aún' : best}`}
          />
          {participation.mode === 'league' ? (
            <StatTile
              icon={Medal}
              iconColor="ranking"
              value={
                participation.league_points == null
                  ? '—'
                  : formatNumber(participation.league_points)
              }
              label="Puntos de Liga"
              accessibilityLabel={
                participation.league_points == null
                  ? 'Puntos de Liga: aún ninguno'
                  : `Puntos de Liga: ${participation.league_points}`
              }
            />
          ) : null}
        </View>
        {participation.mode === 'league' ? (
          <AppText variant="label" color="textMuted" testID="league-standing">
            {leagueStandingLabel(participation)}
          </AppText>
        ) : null}
        <ParticipationRewards participation={participation} />
        {participation.attempts.map((attempt) => (
          <AppText key={attempt.id} color="textMuted">
            {`Intento ${attempt.number} · ${attemptOutcomeLabel(
              attempt,
              participation.metric_kind,
              challenge.unit_label,
            )}`}
          </AppText>
        ))}
        <AppText variant="caption" color="textMuted">
          Cada intento se graba en vídeo y lo revisa una persona. Solo cuentan los validados.
        </AppText>
        {shareable ? (
          <Button
            label="Compartir resultado"
            icon={Share2}
            variant="secondary"
            onPress={() => setSharing(true)}
            fullWidth
          />
        ) : null}
      </ScrollView>
      {sharing && me ? (
        <ShareResultSheet
          result={{
            username: me.username,
            challengeId: challenge.id,
            challengeTitle: challenge.title,
            result: best,
          }}
          displayName={me.display_name}
          onClose={() => setSharing(false)}
        />
      ) : null}
      <View style={styles.footer}>
        <AttemptActions participation={participation} />
      </View>
    </SafeAreaView>
  );
}

function ParticipationSkeleton() {
  return (
    <View
      style={[styles.screen, styles.content]}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel="Cargando tu reto"
    >
      <Skeleton width="25%" height={sizes.chipHeight} radius="full" />
      <Skeleton width="70%" height={typography.h1.lineHeight} />
      <Skeleton width="100%" height={sizes.cardThumb} radius="lg" />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  content: { padding: screenPadding, gap: space[3] },
  back: {
    width: sizes.touchMin,
    height: sizes.touchMin,
    borderRadius: radius.full,
    alignItems: 'center',
    justifyContent: 'center',
  },
  tiles: { flexDirection: 'row', gap: space[2] },
  footer: { paddingHorizontal: screenPadding, paddingVertical: space[3] },
});
