import * as Sharing from 'expo-sharing';
import type { ComponentRef, RefObject } from 'react';
import type { View } from 'react-native';
import { captureRef } from 'react-native-view-shot';

/** Referencia a la vista nativa de la tarjeta (en RN 0.88 `View` es un componente función). */
export type CardRef = ComponentRef<typeof View>;

/**
 * Captura la tarjeta como PNG y abre la hoja de compartir del sistema. Devuelve `false` si el
 * dispositivo no permite compartir archivos (entonces se ofrece solo el texto).
 */
export async function shareCardImage(card: RefObject<CardRef | null>): Promise<boolean> {
  if (!card.current || !(await Sharing.isAvailableAsync())) return false;
  const uri = await captureRef(card, { format: 'png', quality: 1, result: 'tmpfile' });
  await Sharing.shareAsync(uri, { mimeType: 'image/png', dialogTitle: 'Comparte tu resultado' });
  return true;
}
