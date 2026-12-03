import { StyleSheet, View } from 'react-native';

import { AppText, type TextColor } from '@/shared/components';
import { borderWidth, colors, space } from '@/shared/theme';
import { formatDayMonth } from '@/shared/util/date';

import { assetKind, movementAmountLabel, movementReasonLabel, type AssetKind } from '../format';
import type { Movement } from '../types';

const AMOUNT_COLOR: Readonly<Record<AssetKind, TextColor>> = {
  coins: 'coins',
  leagueBonus: 'coins',
  diamonds: 'diamonds',
  xp: 'xp',
  other: 'text',
};

/** Un movimiento del monedero: motivo, reto o temporada, fecha y cantidad con su color de sistema. */
export function MovementRow({ movement }: { movement: Movement }) {
  const amount = movementAmountLabel(movement);
  const reason = movementReasonLabel(movement.reason);
  const context =
    movement.challenge_title ?? (movement.season_id ? `Temporada ${movement.season_id}` : null);
  const date = formatDayMonth(movement.created_at);
  return (
    <View
      style={styles.row}
      accessible
      accessibilityRole="text"
      accessibilityLabel={`${reason}${context ? `, ${context}` : ''}, ${date}: ${amount}`}
    >
      <View style={styles.text}>
        <AppText variant="bodyStrong" numberOfLines={1}>
          {reason}
        </AppText>
        <AppText variant="label" color="textMuted" numberOfLines={1}>
          {context ? `${context} · ${date}` : date}
        </AppText>
      </View>
      <AppText variant="bodyStrong" color={AMOUNT_COLOR[assetKind(movement.asset)]} tabular>
        {amount}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[3],
    paddingVertical: space[3],
    borderBottomWidth: borderWidth.hairline,
    borderBottomColor: colors.border,
  },
  text: { flex: 1, gap: space[1] },
});
