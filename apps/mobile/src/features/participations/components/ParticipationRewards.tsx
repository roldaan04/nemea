import { Gem, Star } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText, StatTile } from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

import { rewardsPendingLabel } from '../format';
import type { Participation } from '../types';

/**
 * XP y diamantes de una participación. Los diamantes (y la XP por puesto en Liga) se reparten al
 * cerrar la semana, con la clasificación final (economía v2, ADR 0009): hasta entonces se dice
 * cuándo llegan en vez de enseñar un «+0» engañoso.
 */
export function ParticipationRewards({ participation }: { participation: Participation }) {
  const pending = rewardsPendingLabel(participation);
  const { xp_earned: xp, diamonds_earned: diamonds } = participation;
  if (xp <= 0 && diamonds <= 0 && pending === null) return null;

  return (
    <View style={styles.block} testID="participation-rewards">
      <View style={styles.tiles}>
        <StatTile
          icon={Star}
          iconColor="xp"
          value={`+${formatNumber(xp)}`}
          label="XP ganada"
          accessibilityLabel={`Has ganado ${xp} de experiencia`}
        />
        <StatTile
          icon={Gem}
          iconColor="diamonds"
          value={pending !== null && diamonds === 0 ? '—' : `+${formatNumber(diamonds)}`}
          label="Diamantes"
          accessibilityLabel={
            pending !== null && diamonds === 0
              ? 'Diamantes: aún por repartir'
              : `Has ganado ${pluralize(diamonds, 'diamante', 'diamantes')}`
          }
        />
      </View>
      {pending ? (
        <AppText variant="label" color="textMuted" testID="rewards-pending">
          {pending}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  block: { gap: space[2] },
  tiles: { flexDirection: 'row', gap: space[2] },
});
