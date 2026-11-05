import { LinearGradient } from 'expo-linear-gradient';
import { ArrowRight } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';

import { AppText, Photo } from '@/shared/components';
import { colors, iconSize, interaction, radius, sizes, space } from '@/shared/theme';

import { describeChallenge } from '../describe';
import type { ChallengeSummary } from '../types';
import { ChallengeChips } from './ChallengeChips';

export type ChallengeHeroProps = {
  challenge: ChallengeSummary;
  onPress: () => void;
  /** Posición en el carrusel, para anunciarla ("Reto destacado 1 de 3"). */
  position: { index: number; total: number };
  /**
   * Muestra el botón circular turquesa. Se oculta cuando la pantalla ya tiene otro CTA primario
   * (un solo CTA primario visible por pantalla).
   */
  showCta?: boolean;
  width: number;
};

// El degradado empieza antes de la mitad para que overline y título queden siempre sobre zona
// oscura (contraste), dejando visible la parte superior de la foto.
const SCRIM_LOCATIONS = [0.1, 0.65] as const;

/** Tarjeta de reto destacado: foto a sangre con degradado, overline, título, chips y flecha. */
export function ChallengeHero({
  challenge,
  onPress,
  position,
  showCta = true,
  width,
}: ChallengeHeroProps) {
  const label = `Reto destacado ${position.index + 1} de ${position.total}: ${describeChallenge(challenge)}`;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityHint="Abre el reto"
      onPress={onPress}
      style={({ pressed }) => [styles.hero, { width }, pressed && styles.pressed]}
    >
      <Photo source={{ uri: challenge.image_url }} style={StyleSheet.absoluteFill} />
      <LinearGradient
        colors={colors.photoScrim}
        locations={SCRIM_LOCATIONS}
        style={StyleSheet.absoluteFill}
      />
      <View style={styles.content}>
        <AppText variant="overline" color="textMuted">
          Reto destacado
        </AppText>
        <View style={styles.titleRow}>
          <AppText
            variant="display"
            numberOfLines={2}
            maxFontSizeMultiplier={1.2}
            style={styles.title}
          >
            {challenge.title}
          </AppText>
          {showCta ? (
            <View style={styles.cta}>
              <ArrowRight size={iconSize.lg} color={colors.onPrimary} />
            </View>
          ) : null}
        </View>
        <ChallengeChips {...challenge} />
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  hero: {
    height: sizes.heroHeight,
    borderRadius: radius.hero,
    overflow: 'hidden',
    backgroundColor: colors.surface,
  },
  pressed: { transform: [{ scale: interaction.pressedScale }] },
  content: { flex: 1, justifyContent: 'flex-end', padding: space[4], gap: space[2] },
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: space[3] },
  title: { flex: 1 },
  cta: {
    width: sizes.ctaRound,
    height: sizes.ctaRound,
    borderRadius: radius.full,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
