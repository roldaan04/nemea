import { Star } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText } from '@/shared/components';
import { colors, iconSize, radius, space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import type { Wallet } from '../types';

/** Fracción del nivel actual ya recorrida (0–1). Los umbrales los envía la API (R23). */
export function levelFraction(wallet: Pick<Wallet, 'xp' | 'level_xp' | 'next_level_xp'>): number {
  const span = wallet.next_level_xp - wallet.level_xp;
  if (span <= 0) return 1;
  return Math.min(1, Math.max(0, (wallet.xp - wallet.level_xp) / span));
}

/** Nivel y barra de XP hacia el siguiente (color `xp`). */
export function LevelProgress({ wallet }: { wallet: Wallet }) {
  const missing = Math.max(0, wallet.next_level_xp - wallet.xp);
  const fraction = levelFraction(wallet);
  return (
    <View
      style={styles.box}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel={`Nivel ${wallet.level}. ${wallet.xp} de experiencia; te faltan ${missing} para el nivel ${wallet.level + 1}`}
      accessibilityValue={{ min: 0, max: 100, now: Math.round(fraction * 100) }}
    >
      <View style={styles.header}>
        <Star size={iconSize.md} color={colors.xp} fill={colors.xp} />
        <AppText variant="h3">Nivel {formatNumber(wallet.level)}</AppText>
        <AppText variant="label" color="textMuted" tabular style={styles.right}>
          {formatNumber(wallet.xp)} / {formatNumber(wallet.next_level_xp)} XP
        </AppText>
      </View>
      <View style={styles.track}>
        <View style={[styles.fill, { width: `${fraction * 100}%` }]} />
      </View>
      <AppText variant="label" color="textMuted">
        Te faltan {formatNumber(missing)} XP para el nivel {formatNumber(wallet.level + 1)}.
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  box: {
    gap: space[2],
    padding: space[4],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
  },
  header: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  right: { marginLeft: 'auto' },
  track: {
    height: space[2],
    borderRadius: radius.full,
    backgroundColor: colors.bg,
    overflow: 'hidden',
  },
  fill: { height: '100%', borderRadius: radius.full, backgroundColor: colors.xp },
});
