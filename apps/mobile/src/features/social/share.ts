import * as Clipboard from 'expo-clipboard';
import { Share } from 'react-native';

/*
 * Compartir texto (invitaciones) con la hoja nativa y copiar códigos. La imagen de un resultado
 * va por `features/share` (captura + expo-sharing).
 */
export async function shareText(message: string): Promise<void> {
  await Share.share({ message });
}

export async function copyText(text: string): Promise<void> {
  await Clipboard.setStringAsync(text);
}
