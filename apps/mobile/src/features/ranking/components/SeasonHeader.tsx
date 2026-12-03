import { CalendarClock } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText } from '@/shared/components';
import { colors, iconSize, space } from '@/shared/theme';

import { seasonName, seasonStatusLabel } from '../format';
import type { Season } from '../types';

export type SeasonHeaderProps = { season: Season; now: Date };

/** Temporada actual y cuánto le queda (o si está en su día de margen). */
export function SeasonHeader({ season, now }: SeasonHeaderProps) {
  return (
    <View testID="season-header" style={styles.row}>
      <CalendarClock size={iconSize.md} color={colors.textMuted} />
      <AppText variant="label" color="textMuted">
        {`Temporada ${seasonName(season.id)} · ${seasonStatusLabel(season, now)}`}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
});
