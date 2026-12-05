import { Image } from 'expo-image';
import { StyleSheet } from 'react-native';

import type { IconName } from '@/shared/icons/registry';
import { REWARD_ASSETS, type RewardAssets, type RewardKind } from '@/shared/icons/rewardAssets';
import { iconContainer } from '@/shared/theme';

import { AppIcon, type IconSize, type IconTint } from './AppIcon';
import type { TextColor } from './AppText';

export type { RewardKind } from '@/shared/icons/rewardAssets';

/** Icono y color de cada recompensa. Un color, un significado (nemea-design §1). */
const REWARD_VISUALS: Record<RewardKind, { icon: IconName; color: TextColor & IconTint }> = {
  coins: { icon: 'coins', color: 'coins' },
  diamond: { icon: 'diamond', color: 'diamonds' },
  xp: { icon: 'xp', color: 'xp' },
  trophy: { icon: 'trophy', color: 'ranking' },
  medal: { icon: 'medal', color: 'ranking' },
  crown: { icon: 'crown', color: 'ranking' },
  achievement: { icon: 'achievement', color: 'xp' },
};

export type RewardIconProps = {
  kind: RewardKind;
  size?: IconSize;
  accessibilityLabel?: string;
  /** Solo para tests: sustituye el mapa de assets registrado. */
  assets?: RewardAssets;
};

/**
 * Icono de recompensa o gamificación. Si hay un dibujo propio registrado (`REWARD_ASSETS`, PNG
 * transparente) lo usa; si no, icono duotono de Phosphor en un círculo teñido con su color.
 */
export function RewardIcon({
  kind,
  size = 'lg',
  accessibilityLabel,
  assets = REWARD_ASSETS,
}: RewardIconProps) {
  const asset = assets[kind];
  if (asset) {
    const side = iconContainer[size];
    return (
      <Image
        source={asset}
        contentFit="contain"
        style={[styles.asset, { width: side, height: side }]}
        accessible={Boolean(accessibilityLabel)}
        accessibilityLabel={accessibilityLabel}
        testID={`reward-asset-${kind}`}
      />
    );
  }
  const { icon, color } = REWARD_VISUALS[kind];
  return (
    <AppIcon
      name={icon}
      variant="reward"
      size={size}
      color={color}
      container={color}
      accessibilityLabel={accessibilityLabel}
      testID={`reward-icon-${kind}`}
    />
  );
}

const styles = StyleSheet.create({
  asset: { flexShrink: 0 },
});
