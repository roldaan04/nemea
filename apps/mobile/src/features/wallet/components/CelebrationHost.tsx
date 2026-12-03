import * as Haptics from 'expo-haptics';
import { Award, Crown, Sparkles, Star, TrendingUp, type LucideIcon } from 'lucide-react-native';
import { useEffect, useState } from 'react';
import { Animated, Easing, Modal, StyleSheet, View } from 'react-native';

import { AppText, Button, type TextColor } from '@/shared/components';
import { useReduceMotion } from '@/shared/hooks/useReduceMotion';
import { colors, iconSize, motion, radius, screenPadding, space } from '@/shared/theme';

import { useCelebrations, useMarkCelebrationSeen } from '../api';
import { celebrationContent, type CelebrationContent } from '../format';
import type { Celebration } from '../types';
import { LevelJumpCounter } from './LevelJumpCounter';

const VISUALS: Readonly<
  Record<CelebrationContent['kind'], { icon: LucideIcon; color: TextColor }>
> = {
  record: { icon: TrendingUp, color: 'primary' },
  achievement: { icon: Award, color: 'xp' },
  level_up: { icon: Star, color: 'xp' },
  season_end: { icon: Crown, color: 'ranking' },
  other: { icon: Sparkles, color: 'primary' },
};

/**
 * Muestra, de una en una, las celebraciones pendientes que guarda el backend (récord, logro,
 * nivel, fin de temporada): es el único sitio con animación especial y háptica `success`
 * (nemea-design §7). Una subida de varios niveles llega como UNA celebración y se anima el salto
 * entero con la XP ganada. Con «reducir movimiento», solo fundido. Al cerrarla se marca como vista.
 */
export function CelebrationHost({ enabled }: { enabled: boolean }) {
  const celebrations = useCelebrations(enabled);
  const markSeen = useMarkCelebrationSeen();
  const current = enabled ? celebrations.data?.[0] : undefined;

  if (!current) return null;
  return (
    <CelebrationModal
      key={current.id}
      celebration={current}
      onClose={() => markSeen.mutate(current.id)}
    />
  );
}

export function CelebrationModal({
  celebration,
  onClose,
}: {
  celebration: Celebration;
  onClose: () => void;
}) {
  const reduceMotion = useReduceMotion();
  const [scale] = useState(() => new Animated.Value(reduceMotion ? 1 : 0.6));
  const content = celebrationContent(celebration);
  const { icon: Icon, color } = VISUALS[content.kind];

  useEffect(() => {
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => undefined);
    if (reduceMotion) {
      scale.setValue(1);
      return;
    }
    Animated.timing(scale, {
      toValue: 1,
      duration: motion.celebration / 2,
      easing: Easing.out(Easing.back(1.6)),
      useNativeDriver: true,
    }).start();
  }, [reduceMotion, scale]);

  return (
    <Modal visible transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View
          style={styles.card}
          accessibilityViewIsModal
          accessible
          accessibilityRole="alert"
          accessibilityLabel={`${content.title}. ${content.body}`}
        >
          <Animated.View style={[styles.badge, { transform: [{ scale }] }]}>
            <Icon size={iconSize.xl} color={colors[color]} />
          </Animated.View>
          {content.levelJump ? (
            <LevelJumpCounter jump={content.levelJump} reduceMotion={reduceMotion} />
          ) : (
            <AppText variant="h1" style={styles.center}>
              {content.title}
            </AppText>
          )}
          <AppText color="textMuted" style={styles.center}>
            {content.body}
          </AppText>
          <Button label="¡Vamos!" onPress={onClose} fullWidth />
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    justifyContent: 'center',
    padding: screenPadding,
    backgroundColor: colors.overlay,
  },
  card: {
    alignItems: 'center',
    gap: space[4],
    padding: space[6],
    borderRadius: radius.hero,
    backgroundColor: colors.surfaceRaised,
  },
  badge: {
    padding: space[4],
    borderRadius: radius.full,
    backgroundColor: colors.primarySoft,
  },
  center: { textAlign: 'center' },
});
