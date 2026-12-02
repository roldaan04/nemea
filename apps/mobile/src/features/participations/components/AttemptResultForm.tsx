import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { isApiError } from '@/shared/api/errors';
import { AppText, Button, TextField } from '@/shared/components';
import { space } from '@/shared/theme';

import { useSubmitResult } from '../api';
import { parseResult } from '../policy';
import type { PendingRecording } from '../recordings';
import type { Participation } from '../types';
import { uploadAttemptVideo, type UploadProgress } from '../videoUpload';

export type AttemptResultFormProps = {
  attemptId: string;
  participation: Participation;
  recording: PendingRecording;
  onSubmitted: (participation: Participation) => void;
};

type Phase =
  | { kind: 'idle' }
  | { kind: 'uploading'; progress: UploadProgress | null }
  | {
      kind: 'submitting';
    };

/**
 * Resultado declarado + envío del vídeo: sube el vídeo directamente a Storage y registra el
 * resultado. Si algo falla, la grabación se conserva y se puede reintentar.
 */
export function AttemptResultForm({
  attemptId,
  participation,
  recording,
  onSubmitted,
}: AttemptResultFormProps) {
  const [input, setInput] = useState('');
  const [fieldError, setFieldError] = useState<string | undefined>();
  const [failure, setFailure] = useState<string | null>(null);
  const [phase, setPhase] = useState<Phase>({ kind: 'idle' });
  const submit = useSubmitResult();
  const isTime = participation.metric_kind === 'time';
  const unit = participation.challenge.unit_label ?? 'resultado';

  const send = async () => {
    const parsed = parseResult(input, participation.metric_kind);
    if (!parsed.ok) {
      setFieldError(parsed.message);
      return;
    }
    setFieldError(undefined);
    setFailure(null);
    try {
      setPhase({ kind: 'uploading', progress: null });
      const contentType = await uploadAttemptVideo({
        attemptId,
        uri: recording.uri,
        onProgress: (progress) => setPhase({ kind: 'uploading', progress }),
      });
      setPhase({ kind: 'submitting' });
      const updated = await submit.mutateAsync({
        attemptId,
        value: parsed.value,
        video: { content_type: contentType, duration_ms: recording.durationMs },
      });
      onSubmitted(updated);
    } catch (error) {
      setPhase({ kind: 'idle' });
      setFailure(
        isApiError(error)
          ? error.message
          : 'No hemos podido subir el vídeo. Revisa tu conexión y vuelve a intentarlo.',
      );
    }
  };

  const busy = phase.kind !== 'idle';
  const percent =
    phase.kind === 'uploading' && phase.progress && phase.progress.total > 0
      ? Math.round((phase.progress.sent / phase.progress.total) * 100)
      : null;

  return (
    <View style={styles.container}>
      <AppText variant="h2" accessibilityRole="header">
        ¿Cuál ha sido tu resultado?
      </AppText>
      <AppText color="textMuted">
        Escríbelo tal como se ve en el vídeo. Un revisor lo comprobará antes de que cuente.
      </AppText>
      <TextField
        label={isTime ? 'Tiempo (segundos)' : `Número de ${unit}`}
        value={input}
        onChangeText={setInput}
        keyboardType={isTime ? 'decimal-pad' : 'number-pad'}
        placeholder={isTime ? '12,34' : '0'}
        error={fieldError}
        editable={!busy}
      />
      {phase.kind === 'uploading' ? (
        <AppText color="textMuted" accessibilityLiveRegion="polite">
          {percent === null ? 'Subiendo el vídeo…' : `Subiendo el vídeo… ${percent} %`}
        </AppText>
      ) : null}
      {phase.kind === 'submitting' ? (
        <AppText color="textMuted" accessibilityLiveRegion="polite">
          Registrando tu resultado…
        </AppText>
      ) : null}
      {failure ? (
        <AppText color="danger" accessibilityLiveRegion="polite">
          {failure}
        </AppText>
      ) : null}
      <Button
        label={failure ? 'Reintentar envío' : 'Enviar a validar'}
        onPress={() => void send()}
        loading={busy}
        fullWidth
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: space[3] },
});
