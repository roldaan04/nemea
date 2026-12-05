import { StyleSheet, View } from 'react-native';

import type { components } from '@/shared/api/schema';
import { AppIcon, AppText } from '@/shared/components';
import { borderWidth, colors, radius, space } from '@/shared/theme';
import { pluralize } from '@/shared/util/format';

import { pointsLabel, seasonName, standingLabel } from '../format';

export type SeasonHistoryItem = components['schemas']['SeasonHistoryItem'];

const PODIUM_RANK = 3;

/**
 * Temporadas cerradas de un jugador (clasificación final congelada, R20): mes, puesto entre
 * cuántos, puntos y retos de Liga puntuados. El podio lleva trofeo (icono + texto, no solo color).
 */
export function SeasonHistoryList({
  items,
  emptyText,
}: {
  items: SeasonHistoryItem[];
  emptyText: string;
}) {
  if (items.length === 0) return <AppText color="textMuted">{emptyText}</AppText>;
  return (
    <View style={styles.list} testID="season-history">
      {items.map((item) => {
        const standing = standingLabel(item.rank, item.total_players);
        const retos = pluralize(item.participations, 'reto', 'retos');
        return (
          <View
            key={item.season_id}
            style={styles.row}
            accessible
            accessibilityLabel={`${seasonName(item.season_id)}: ${standing}, ${pluralize(item.points, 'punto', 'puntos')}, ${retos} de Liga`}
          >
            <AppIcon
              name={item.rank <= PODIUM_RANK ? 'trophy' : 'calendar'}
              variant={item.rank <= PODIUM_RANK ? 'reward' : 'functional'}
              container={item.rank <= PODIUM_RANK ? 'ranking' : 'neutral'}
              size="sm"
            />
            <View style={styles.flex}>
              <AppText variant="bodyStrong">{seasonName(item.season_id)}</AppText>
              <AppText variant="label" color="textMuted" tabular>
                {standing} · {retos}
              </AppText>
            </View>
            <AppText variant="bodyStrong" color="ranking" tabular>
              {pointsLabel(item.points)}
            </AppText>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[2] },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[3],
    padding: space[3],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  flex: { flex: 1, gap: space[1] },
});
