import { StyleSheet, View } from 'react-native';

import { AppIcon, AppText } from '@/shared/components';
import { space } from '@/shared/theme';

import { seasonName, seasonStatusLabel } from '../format';
import type { Season } from '../types';

export type SeasonHeaderProps = { season: Season; now: Date };

/** Temporada actual y cuánto le queda (o si está en su día de margen). */
export function SeasonHeader({ season, now }: SeasonHeaderProps) {
  return (
    <View testID="season-header" style={styles.row}>
      <AppIcon name="calendar" color="textMuted" />
      <AppText variant="label" color="textMuted">
        {`Temporada ${seasonName(season.id)} · ${seasonStatusLabel(season, now)}`}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
});
