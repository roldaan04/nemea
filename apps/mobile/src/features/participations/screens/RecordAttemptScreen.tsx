import { useCameraPermissions } from 'expo-camera';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Camera, X } from 'lucide-react-native';
import { Alert, Linking, Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useChallenge } from '@/features/challenges/api';
import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import { AppText, EmptyState, ErrorState, Skeleton } from '@/shared/components';
import { colors, iconSize, radius, screenPadding, sizes, space } from '@/shared/theme';
import { isUuid } from '@/shared/util/uuid';

import { useAbandonAttempt, useParticipation, useStartRecording } from '../api';
import { AttemptRecorder } from '../components/AttemptRecorder';
import { AttemptResultForm } from '../components/AttemptResultForm';
import { recordingLimitSeconds } from '../policy';
import { useRecordings } from '../recordings';

/**
 * Ejecución de un intento (`/participations/[id]/record`): grabar sin audio → escribir el
 * resultado → subir el vídeo y enviarlo a validar. La X sale del intento: antes de pulsar «Grabar»
 * no lo gasta (por si entraste sin querer); desde que se graba, cuenta como gastado.
 */
export function RecordAttemptScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const validId = isUuid(id);
  const participation = useParticipation(id, { enabled: validId });
  const challenge = useChallenge(participation.data?.challenge.id ?? '', {
    enabled: Boolean(participation.data),
  });
  const [permission, requestPermission] = useCameraPermissions();
  const abandon = useAbandonAttempt();
  const startRecording = useStartRecording();
  const attemptId = participation.data?.attempt_in_progress_id ?? null;
  const recording = useRecordings((state) => (attemptId ? state.byAttempt[attemptId] : undefined));
  const saveRecording = useRecordings((state) => state.save);
  const clearRecording = useRecordings((state) => state.clear);
  const leave = () => (router.canGoBack() ? router.back() : router.replace('/challenges'));

  if (validId && participation.isPending) return <RecordSkeleton />;
  if (!validId || failedWithoutData(participation) || !participation.data) {
    return (
      <SafeAreaView edges={['top']} style={styles.screen}>
        <ErrorState
          message="No hemos podido cargar tu reto. Comprueba tu conexión y vuelve a intentarlo."
          onRetry={() => void participation.refetch()}
        />
      </SafeAreaView>
    );
  }
  const data = participation.data;
  if (!attemptId) {
    return (
      <SafeAreaView edges={['top']} style={styles.screen}>
        <EmptyState
          icon={Camera}
          title="No tienes un intento en curso"
          message="Empieza un intento desde tu reto para grabarlo."
          action={{ label: 'Volver a mi reto', onPress: leave }}
        />
      </SafeAreaView>
    );
  }

  const attempt = data.attempts.find((item) => item.id === attemptId);
  const attemptNumber = attempt?.number ?? 1;
  // La API es la fuente de verdad; la grabación local cubre el instante antes de refrescar.
  const recordingStarted = Boolean(attempt?.recording_started_at) || recording !== undefined;

  const exit = () =>
    abandon.mutate(attemptId, {
      onSuccess: () => {
        clearRecording(attemptId);
        leave();
      },
      onError: (error) => {
        // Un intento sin grabar ya liberado (p. ej. un reintento tras perder la respuesta).
        if (isApiError(error, 'attempt_not_found')) leave();
      },
    });
  const confirmExit = () =>
    recordingStarted
      ? Alert.alert(
          '¿Abandonar el intento?',
          'Ya has grabado: contará como intento gastado y no podrás registrarlo.',
          [
            { text: 'Seguir', style: 'cancel' },
            { text: 'Abandonar', style: 'destructive', onPress: exit },
          ],
        )
      : Alert.alert(
          '¿Salir sin grabar?',
          'Aún no has grabado, así que no pierdes el intento. Podrás empezarlo cuando quieras.',
          [
            { text: 'Seguir', style: 'cancel' },
            { text: 'Salir', onPress: exit },
          ],
        );

  return (
    <SafeAreaView edges={['top', 'bottom']} style={styles.screen}>
      <View style={styles.header}>
        <View style={styles.titles}>
          <AppText variant="h3" accessibilityRole="header" numberOfLines={1}>
            {data.challenge.title}
          </AppText>
          <AppText variant="label" color="textMuted">
            {`Intento ${attemptNumber}/${data.max_attempts}`}
          </AppText>
        </View>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={recordingStarted ? 'Abandonar el intento' : 'Salir sin grabar'}
          onPress={confirmExit}
          style={styles.close}
        >
          <X size={iconSize.lg} color={colors.text} />
        </Pressable>
      </View>
      <View style={styles.body}>
        {recording ? (
          <AttemptResultForm
            attemptId={attemptId}
            participation={data}
            recording={recording}
            onSubmitted={() => {
              clearRecording(attemptId);
              leave();
            }}
          />
        ) : !permission ? (
          <RecordSkeleton />
        ) : !permission.granted ? (
          <EmptyState
            icon={Camera}
            title="Necesitamos la cámara"
            message="Graba el intento para que se pueda validar. No se graba audio."
            action={
              permission.canAskAgain
                ? { label: 'Permitir cámara', onPress: () => void requestPermission() }
                : { label: 'Abrir ajustes', onPress: () => void Linking.openSettings() }
            }
          />
        ) : (
          <>
            {recordingStarted ? null : (
              <AppText variant="label" color="textMuted" testID="before-recording-hint">
                Hasta que pulses «Grabar» puedes salir sin gastar el intento. Desde ese momento
                cuenta.
              </AppText>
            )}
            <AttemptRecorder
              limitSeconds={recordingLimitSeconds(challenge.data?.metric.time_limit_seconds)}
              onBeforeRecord={() => startRecording.mutateAsync(attemptId)}
              onRecorded={(result) => saveRecording(attemptId, result)}
            />
          </>
        )}
      </View>
    </SafeAreaView>
  );
}

function RecordSkeleton() {
  return (
    <View
      style={[styles.screen, styles.body]}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel="Preparando la cámara"
    >
      <Skeleton width="100%" height={sizes.detailHeroHeight} radius="lg" />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[3],
    paddingHorizontal: screenPadding,
    paddingVertical: space[2],
  },
  titles: { flex: 1 },
  close: {
    width: sizes.touchMin,
    height: sizes.touchMin,
    borderRadius: radius.full,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surface,
  },
  body: { flex: 1, padding: screenPadding },
});
