import { StyleSheet, View } from 'react-native';

import { borderWidth, colors, radius, sizes } from '@/shared/theme';

import { AppText } from './AppText';

export type AvatarProps = {
  name: string;
  size?: 'sm' | 'md' | 'lg';
};

const SIZE = { sm: sizes.avatarSm, md: sizes.avatarMd, lg: sizes.avatarLg } as const;

/** Iniciales a partir del nombre ("David Roldán" → "DR"). */
export function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  const letters = parts.length > 1 ? [parts[0], parts[parts.length - 1]] : parts;
  return letters.map((part) => part?.charAt(0).toUpperCase() ?? '').join('');
}

/**
 * Avatar con iniciales (las fotos y marcos cosméticos llegan con el perfil, Fases 1 y 6).
 * Es decorativo: el nombre ya aparece junto a él.
 */
export function Avatar({ name, size = 'md' }: AvatarProps) {
  const dimension = SIZE[size];
  return (
    <View
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      style={[styles.avatar, { width: dimension, height: dimension }]}
    >
      <AppText variant={size === 'lg' ? 'h2' : 'bodyStrong'} color="primary">
        {initialsOf(name)}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  avatar: {
    borderRadius: radius.full,
    backgroundColor: colors.surfaceRaised,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
