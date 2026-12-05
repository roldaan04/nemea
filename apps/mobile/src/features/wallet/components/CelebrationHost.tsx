import type { IconName } from '@/shared/icons/registry';
import * as Haptics from 'expo-haptics';
import { useEffect, useState } from 'react';
import { Animated, Easing, Modal, StyleSheet, View } from 'react-native';

import { AppIcon, AppText, Button, type IconTint } from '@/shared/components';
import { useReduceMotion } from '@/shared/hooks/useReduceMotion';
import { colors, motion, radius, screenPadding, space } from '@/shared/theme';

import { useCelebrations, useMarkCelebrationSeen } from '../api';
import { celebrationContent, type CelebrationContent } from '../format';
import type { Celebration } from '../types';
import { LevelJumpCounter } from './LevelJumpCounter';

const VISUALS: Readonly<Record<CelebrationContent['kind'], { icon: IconName; color: IconTint }>> = {
  record: { icon: 'record', color: 'primary' },
  achievement: { icon: 'achievement', color: 'xp' },
  level_up: { icon: 'xp', color: 'xp' },
  season_end: { icon: 'crown', color: 'ranking' },
  other: { icon: 'sparkle', color: 'primary' },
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
  const { icon, color } = VISUALS[content.kind];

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
          <Animated.View style={{ transform: [{ scale }] }}>
            <AppIcon name={icon} variant="reward" size="xl" container={color} />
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
  center: { textAlign: 'center' },
});
