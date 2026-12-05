import { CameraView, type CameraType } from 'expo-camera';
import { SwitchCamera } from 'lucide-react-native';
import { useEffect, useRef, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { AppText, Button } from '@/shared/components';
import { colors, iconSize, radius, sizes, space } from '@/shared/theme';

import { MAX_RECORDING_BYTES, RECORDING_BITRATE } from '../policy';
import type { PendingRecording } from '../recordings';

export type AttemptRecorderProps = {
  /** Duración máxima de la grabación (segundos): tiempo fijo del reto más margen, o 10 min. */
  limitSeconds: number;
  onRecorded: (recording: PendingRecording) => void;
  /**
   * Se espera antes de que la cámara grabe (marca el intento como gastado en la API). Si falla,
   * no se graba.
   */
  onBeforeRecord?: () => Promise<unknown>;
};

const formatClock = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

/**
 * Cámara del intento: se graba una sola vez (antitrampas), sin audio, con límite de duración y de
 * tamaño. El cronómetro solo informa: la duración real la ve el revisor en el vídeo.
 */
export function AttemptRecorder({
  limitSeconds,
  onRecorded,
  onBeforeRecord,
}: AttemptRecorderProps) {
  const camera = useRef<CameraView>(null);
  const [facing, setFacing] = useState<CameraType>('back');
  const [recording, setRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [failed, setFailed] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [notStarted, setNotStarted] = useState(false);

  useEffect(() => {
    if (!recording) return;
    const timer = setInterval(() => setElapsed((seconds) => seconds + 1), 1000);
    return () => clearInterval(timer);
  }, [recording]);

  const start = async () => {
    setFailed(false);
    setNotStarted(false);
    if (onBeforeRecord) {
      setPreparing(true);
      try {
        await onBeforeRecord();
      } catch {
        setNotStarted(true);
        return;
      } finally {
        setPreparing(false);
      }
    }
    setElapsed(0);
    setRecording(true);
    const startedAt = Date.now();
    try {
      const video = await camera.current?.recordAsync({
        maxDuration: limitSeconds,
        maxFileSize: MAX_RECORDING_BYTES,
      });
      setRecording(false);
      if (!video?.uri) {
        setFailed(true);
        return;
      }
      onRecorded({ uri: video.uri, durationMs: Math.max(1000, Date.now() - startedAt) });
    } catch {
      setRecording(false);
      setFailed(true);
    }
  };

  return (
    <View style={styles.container}>
      <CameraView
        ref={camera}
        style={styles.camera}
        mode="video"
        facing={facing}
        mute
        videoQuality="720p"
        videoBitrate={RECORDING_BITRATE}
      />
      <View style={styles.overlay}>
        <AppText
          variant="h2"
          tabular
          accessibilityLiveRegion="polite"
          accessibilityLabel={
            recording
              ? `Grabando: ${elapsed} segundos de ${limitSeconds}`
              : `Límite de grabación: ${limitSeconds} segundos`
          }
        >
          {recording ? formatClock(elapsed) : `Máx. ${formatClock(limitSeconds)}`}
        </AppText>
        {failed ? (
          <AppText color="danger">No hemos podido grabar. Inténtalo de nuevo.</AppText>
        ) : null}
        {notStarted ? (
          <AppText color="danger" accessibilityLiveRegion="polite">
            No hemos podido empezar la grabación. Comprueba tu conexión: el intento sigue sin
            gastar.
          </AppText>
        ) : null}
        <View style={styles.controls}>
          <View style={styles.action}>
            {recording ? (
              <Button label="Parar" onPress={() => camera.current?.stopRecording()} fullWidth />
            ) : (
              <Button label="Grabar" onPress={() => void start()} loading={preparing} fullWidth />
            )}
          </View>
          {!recording ? (
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Cambiar de cámara"
              onPress={() => setFacing((side) => (side === 'back' ? 'front' : 'back'))}
              style={styles.flip}
            >
              <SwitchCamera size={iconSize.lg} color={colors.text} />
            </Pressable>
          ) : null}
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, borderRadius: radius.lg, overflow: 'hidden' },
  camera: { flex: 1 },
  overlay: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    padding: space[4],
    gap: space[3],
    alignItems: 'center',
    backgroundColor: colors.overlay,
  },
  controls: { flexDirection: 'row', alignItems: 'center', gap: space[3], alignSelf: 'stretch' },
  action: { flex: 1 },
  flip: {
    width: sizes.touchMin,
    height: sizes.touchMin,
    borderRadius: radius.full,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surface,
  },
});
