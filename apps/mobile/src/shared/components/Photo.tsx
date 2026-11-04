import { Image, type ImageProps } from 'expo-image';
import { StyleSheet } from 'react-native';

import { colors, motion } from '@/shared/theme';

export type PhotoSource = ImageProps['source'];

export type PhotoProps = {
  source: PhotoSource;
  style?: ImageProps['style'];
};

/**
 * Foto con placeholder `surface` y transición corta (nemea-design §6). Decorativa: el contenedor
 * que la usa describe su contenido a los lectores de pantalla.
 */
export function Photo({ source, style }: PhotoProps) {
  return (
    <Image
      source={source}
      style={[styles.image, style]}
      contentFit="cover"
      transition={motion.fast}
      accessible={false}
      accessibilityElementsHidden
    />
  );
}

const styles = StyleSheet.create({
  image: { backgroundColor: colors.surface },
});
