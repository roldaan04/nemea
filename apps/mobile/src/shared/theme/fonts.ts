import { Inter_400Regular } from '@expo-google-fonts/inter/400Regular';
import { Inter_500Medium } from '@expo-google-fonts/inter/500Medium';
import { Inter_600SemiBold } from '@expo-google-fonts/inter/600SemiBold';
import { Sora_600SemiBold } from '@expo-google-fonts/sora/600SemiBold';
import { Sora_700Bold } from '@expo-google-fonts/sora/700Bold';

import { fonts } from './tokens';

/**
 * Archivos de fuente indexados por el nombre de familia que usan los tokens (`fonts.*`).
 *
 * Se importan por subruta para que Metro solo empaquete los 5 pesos que usamos, no los 8+ de
 * cada familia que arrastraría el índice del paquete.
 */
export const fontAssets = {
  [fonts.display]: Sora_700Bold,
  [fonts.heading]: Sora_600SemiBold,
  [fonts.body]: Inter_400Regular,
  [fonts.bodyMedium]: Inter_500Medium,
  [fonts.bodySemibold]: Inter_600SemiBold,
} as const;
