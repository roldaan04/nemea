import { Image as ImageIcon, Share2 } from 'lucide-react-native';
import { useRef, useState } from 'react';
import { Modal, StyleSheet, View } from 'react-native';

import { shareText } from '@/features/social/share';
import { AppText, Button } from '@/shared/components';
import { colors, radius, screenPadding, space } from '@/shared/theme';

import { shareCardImage, type CardRef } from './capture';
import { resultShareMessage, type SharedResult } from './message';
import { ShareCard } from './ShareCard';

/**
 * Vista previa de la pieza compartible con dos salidas: imagen (para historias y chats) o texto
 * con el enlace al reto (WhatsApp no adjunta texto a una imagen compartida).
 */
export function ShareResultSheet({
  result,
  displayName,
  onClose,
}: {
  result: SharedResult;
  displayName: string;
  onClose: () => void;
}) {
  const card = useRef<CardRef>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const shareImage = () => {
    setBusy(true);
    setFailed(false);
    shareCardImage(card)
      .then((shared) => {
        if (!shared) setFailed(true);
      })
      .catch(() => setFailed(true))
      .finally(() => setBusy(false));
  };

  return (
    <Modal visible transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet} accessibilityViewIsModal>
          <AppText variant="h2" accessibilityRole="header">
            Presume de marca
          </AppText>
          <ShareCard result={result} displayName={displayName} cardRef={card} />
          {failed ? (
            <AppText color="danger">
              No hemos podido preparar la imagen. Comparte el texto con el enlace.
            </AppText>
          ) : null}
          <Button
            label="Compartir imagen"
            icon={ImageIcon}
            onPress={shareImage}
            loading={busy}
            fullWidth
          />
          <Button
            label="Compartir texto con enlace"
            icon={Share2}
            variant="secondary"
            onPress={() => void shareText(resultShareMessage(result)).catch(() => undefined)}
            fullWidth
          />
          <Button label="Cerrar" variant="ghost" onPress={onClose} />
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
    gap: space[3],
    padding: space[5],
    borderRadius: radius.hero,
    backgroundColor: colors.surfaceRaised,
  },
});
