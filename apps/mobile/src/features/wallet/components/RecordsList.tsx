import { StyleSheet, View } from 'react-native';

import { formatResult } from '@/features/participations/format';
import { AppText } from '@/shared/components';
import { borderWidth, colors, space } from '@/shared/theme';
import { formatDayMonth } from '@/shared/util/date';

import type { PersonalRecord } from '../types';

const DEFAULT_EMPTY =
  'Aún no tienes récords. Cuando te validen un reto, aquí verás tu mejor marca.';

/**
 * Récords personales: mejor resultado validado por reto, en Liga o Libre (R24). También se usa en
 * el perfil de un amigo (Fase 7), con otro texto para el estado vacío.
 */
export function RecordsList({
  records,
  emptyText = DEFAULT_EMPTY,
}: {
  records: PersonalRecord[];
  emptyText?: string;
}) {
  if (records.length === 0) {
    return <AppText color="textMuted">{emptyText}</AppText>;
  }
  return (
    <View>
      {records.map((record) => {
        const value = formatResult(record.best_value, record.metric_kind, record.unit_label);
        const date = formatDayMonth(record.achieved_at);
        return (
          <View
            key={record.challenge_id}
            style={styles.row}
            accessible
            accessibilityRole="text"
            accessibilityLabel={`${record.challenge_title}: ${value}, el ${date}`}
          >
            <View style={styles.text}>
              <AppText variant="bodyStrong" numberOfLines={1}>
                {record.challenge_title}
              </AppText>
              <AppText variant="label" color="textMuted">
                {date}
              </AppText>
            </View>
            <AppText variant="h3" tabular>
              {value}
            </AppText>
          </View>
        );
      })}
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
