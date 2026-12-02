import { useRouter } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { isApiError } from '@/shared/api/errors';
import { AppText, Button } from '@/shared/components';
import { space } from '@/shared/theme';

import { useStartAttempt } from '../api';
import { useIntentKey } from '../idempotency';
import type { Participation } from '../types';

export type AttemptActionsProps = { participation: Participation };

/**
 * Acción principal de la participación: «Continuar intento» si hay uno en curso; si no, «Empezar
 * intento N/M» mientras queden intentos y esté abierta. La clave de idempotencia es una por
 * intención: se reutiliza en reintentos y se renueva al empezar.
 */
export function AttemptActions({ participation }: AttemptActionsProps) {
  const router = useRouter();
  const start = useStartAttempt();
  const { key, renew } = useIntentKey();
  const openRecorder = () =>
    router.push({ pathname: '/participations/[id]/record', params: { id: participation.id } });

  if (participation.attempt_in_progress_id) {
    return <Button label="Continuar intento" onPress={openRecorder} fullWidth />;
  }
  if (
    participation.state !== 'active' ||
    participation.attempts_used >= participation.max_attempts
  ) {
    return (
      <AppText variant="caption" color="textMuted" style={styles.centered}>
        {participation.state === 'expired'
          ? 'La semana de Liga terminó: este reto ya no admite intentos.'
          : 'Has usado todos tus intentos. Los resultados cuentan cuando se validan.'}
      </AppText>
    );
  }

  const next = participation.attempts_used + 1;
  return (
    <View style={styles.column}>
      <Button
        label={`Empezar intento ${next}/${participation.max_attempts}`}
        loading={start.isPending}
        onPress={() =>
          start.mutate(
            { participationId: participation.id, idempotencyKey: key },
            {
              onSuccess: () => {
                renew();
                openRecorder();
              },
            },
          )
        }
        fullWidth
        accessibilityHint="Un intento empezado cuenta aunque no lo termines"
      />
      <AppText variant="caption" color="textMuted" style={styles.centered}>
        Un intento empezado cuenta aunque no lo termines. Graba de principio a fin.
      </AppText>
      {start.isError ? (
        <AppText color="danger" accessibilityLiveRegion="polite">
          {isApiError(start.error)
            ? start.error.message
            : 'No hemos podido empezar el intento. Inténtalo de nuevo.'}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  column: { gap: space[2] },
  centered: { textAlign: 'center' },
});
