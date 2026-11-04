import { StyleSheet, View } from 'react-native';

import { LeagueSlotCard } from '@/features/league/components/LeagueSlotCard';
import { AppText, SectionHeader } from '@/shared/components';
import { space } from '@/shared/theme';
import { formatWeekday } from '@/shared/util/date';

import type { HomeSummary } from '../types';

export type LeagueSectionProps = {
  league: HomeSummary['league'];
  onChooseChallenge: () => void;
};

/**
 * «Tus retos de Liga x/y»: huecos de la semana y cuándo se reinician. El número de huecos sale
 * de los datos del backend (R2), no de una constante del móvil.
 */
export function LeagueSection({ league, onChooseChallenge }: LeagueSectionProps) {
  const total = league.slots.length;
  const used = league.slots.filter((slot) => slot.kind === 'used').length;

  return (
    <View style={styles.section}>
      <SectionHeader
        title="Tus retos de Liga"
        accessory={
          <AppText
            variant="bodyStrong"
            color="primary"
            tabular
            accessibilityLabel={`${used} de ${total} retos de Liga usados esta semana`}
          >
            {used}/{total}
          </AppText>
        }
      />
      <View style={styles.slots}>
        {league.slots.map((slot, index) => (
          <LeagueSlotCard
            key={slot.kind === 'used' ? slot.challenge.id : `free-${index}`}
            slot={slot}
            index={index}
            onChooseChallenge={onChooseChallenge}
          />
        ))}
      </View>
      <AppText variant="caption" color="textMuted">
        Tus huecos de Liga se reinician el {formatWeekday(league.resetsAt)}.
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[3] },
  slots: { flexDirection: 'row', gap: space[2] },
});
