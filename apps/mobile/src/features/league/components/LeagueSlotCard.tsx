import { Plus } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';

import { AppText, Photo } from '@/shared/components';
import { borderWidth, colors, iconSize, interaction, radius, sizes, space } from '@/shared/theme';

import type { LeagueSlot } from '../types';

const ORDINALS = ['primer', 'segundo', 'tercer'];

/** "primer", "segundo", "tercer"… a partir de la posición del hueco (0-based). */
export function slotOrdinal(index: number): string {
  return ORDINALS[index] ?? `${index + 1}.º`;
}

export type LeagueSlotCardProps = {
  slot: LeagueSlot;
  /** Posición del hueco en la semana (0-based). */
  index: number;
  /** Solo para huecos libres: lleva a elegir reto. */
  onChooseChallenge: () => void;
};

/** Hueco de Liga de la semana (componentes.md · LeagueSlotCard). */
export function LeagueSlotCard({ slot, index, onChooseChallenge }: LeagueSlotCardProps) {
  if (slot.kind === 'used') {
    return (
      <View
        style={[styles.card, styles.used]}
        accessible
        accessibilityLabel={`Reto de Liga ${index + 1}: ${slot.challenge.title}, esta semana`}
      >
        <Photo source={{ uri: slot.challenge.image_url }} style={styles.photo} />
        <View style={styles.caption}>
          <AppText variant="label" numberOfLines={2}>
            {slot.challenge.title}
          </AppText>
          <AppText variant="caption" color="textMuted">
            Esta semana
          </AppText>
        </View>
      </View>
    );
  }

  const label = `Elige tu ${slotOrdinal(index)} reto`;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Hueco de Liga libre. ${label}`}
      onPress={onChooseChallenge}
      style={({ pressed }) => [styles.card, styles.free, pressed && styles.pressed]}
    >
      <Plus size={iconSize.lg} color={colors.textMuted} />
      <AppText variant="label" color="textMuted" style={styles.centered}>
        {label}
      </AppText>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    flex: 1,
    height: sizes.slotCardHeight,
    borderRadius: radius.lg,
    borderWidth: borderWidth.hairline,
    overflow: 'hidden',
  },
  used: { backgroundColor: colors.surface, borderColor: colors.border },
  photo: { flex: 1 },
  caption: { padding: space[2], gap: space[1] },
  free: {
    borderStyle: 'dashed',
    borderColor: colors.borderStrong,
    alignItems: 'center',
    justifyContent: 'center',
    gap: space[2],
    padding: space[2],
  },
  pressed: { backgroundColor: colors.surface, transform: [{ scale: interaction.pressedScale }] },
  centered: { textAlign: 'center' },
});
