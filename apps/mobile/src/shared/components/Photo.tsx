import { Image, type ImageProps } from 'expo-image';
import { useEffect, useRef, useState } from 'react';
import { StyleSheet } from 'react-native';

import { colors, motion } from '@/shared/theme';

export type PhotoSource = ImageProps['source'];

export type PhotoProps = {
  source: PhotoSource;
  style?: ImageProps['style'];
  testID?: string;
};

/**
 * Esperas entre reintentos si la foto falla. Regresión (prueba manual Fase 3): Inicio se monta al
 * arrancar y, si una foto fallaba entonces (sin red, o aún no subida al bucket), no se volvía a
 * pedir mientras la pantalla siguiera montada. Ahora se reintenta con espera creciente y tope.
 */
export const PHOTO_RETRY_DELAYS_MS = [1_000, 3_000, 10_000, 30_000, 30_000, 30_000] as const;

function uriOf(source: PhotoSource): string | undefined {
  if (source && typeof source === 'object' && !Array.isArray(source) && 'uri' in source) {
    return typeof source.uri === 'string' ? source.uri : undefined;
  }
  return undefined;
}

/**
 * Foto con placeholder `surface` y transición corta (nemea-design §6). Decorativa: el contenedor
 * que la usa describe su contenido a los lectores de pantalla.
 */
export function Photo({ source, style, testID }: PhotoProps) {
  const uri = uriOf(source);
  const [retry, setRetry] = useState({ uri, count: 0 });
  // Si cambia la URL, se empieza de cero sin esperar a un efecto.
  const count = retry.uri === uri ? retry.count : 0;
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    [],
  );

  const scheduleRetry = () => {
    const delay = PHOTO_RETRY_DELAYS_MS[count];
    if (uri === undefined || delay === undefined) return;
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setRetry({ uri, count: count + 1 }), delay);
  };

  return (
    <Image
      // La clave fuerza a montar el `Image` de nuevo: así vuelve a pedir la foto.
      key={`${uri ?? 'local'}#${count}`}
      testID={testID}
      recyclingKey={`${uri ?? 'local'}#${count}`}
      source={source}
      style={[styles.image, style]}
      contentFit="cover"
      transition={motion.fast}
      onError={scheduleRetry}
      accessible={false}
      accessibilityElementsHidden
    />
  );
}

const styles = StyleSheet.create({
  image: { backgroundColor: colors.surface },
});
