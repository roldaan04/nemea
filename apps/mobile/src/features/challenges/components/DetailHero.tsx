import { LinearGradient } from 'expo-linear-gradient';
import { ArrowLeft } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Photo } from '@/shared/components';
import { colors, iconSize, interaction, radius, sizes, space } from '@/shared/theme';

export type DetailHeroProps = {
  imageUrl: string;
  onBack: () => void;
};

const SCRIM_LOCATIONS = [0.35, 1] as const;

/**
 * Foto a sangre del detalle con botón atrás (pantallas.md §3). El degradado funde la foto con el
 * fondo para que el título, debajo, mantenga el contraste.
 */
export function DetailHero({ imageUrl, onBack }: DetailHeroProps) {
  return (
    <View style={styles.hero}>
      <Photo source={{ uri: imageUrl }} style={StyleSheet.absoluteFill} />
      <LinearGradient
        colors={colors.photoScrim}
        locations={SCRIM_LOCATIONS}
        style={StyleSheet.absoluteFill}
      />
      <SafeAreaView edges={['top']} style={styles.bar}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Volver"
          onPress={onBack}
          style={({ pressed }) => [styles.back, pressed && styles.pressed]}
        >
          <ArrowLeft size={iconSize.lg} color={colors.text} />
        </Pressable>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  hero: { height: sizes.detailHeroHeight, backgroundColor: colors.surface },
  bar: { paddingHorizontal: space[4], paddingTop: space[2] },
  back: {
    width: sizes.touchMin,
    height: sizes.touchMin,
    borderRadius: radius.full,
    backgroundColor: colors.overlay,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: interaction.pressedOpacity },
});
