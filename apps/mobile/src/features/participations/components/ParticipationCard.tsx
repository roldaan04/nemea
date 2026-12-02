import { StyleSheet, View } from 'react-native';

import { AppText, Button, Card, Chip } from '@/shared/components';
import { space } from '@/shared/theme';

import { attemptsUsedLabel, formatResult, participationStateLabel } from '../format';
import type { Participation } from '../types';

export type ParticipationCardProps = {
  participation: Participation;
  onOpen: (participation: Participation) => void;
};

/**
 * Participación en «Mis retos»: reto, modalidad, estado, intentos y mejor resultado. Con un intento
 * en curso ofrece siempre «Continuar intento».
 */
export function ParticipationCard({ participation, onOpen }: ParticipationCardProps) {
  const { challenge, best_result: best } = participation;
  const result =
    best === null
      ? 'Sin resultado'
      : formatResult(best, participation.metric_kind, challenge.unit_label);
  const stateLabel = participationStateLabel(participation.state);

  return (
    <Card
      onPress={() => onOpen(participation)}
      accessibilityLabel={
        `${challenge.title}. ${participation.mode === 'league' ? 'Reto de Liga' : 'Reto Libre'}, ` +
        `${stateLabel}, intentos ${attemptsUsedLabel(participation)}, mejor resultado: ${result}.`
      }
      accessibilityHint="Abre tu participación"
    >
      <View style={styles.body}>
        <View style={styles.row}>
          <AppText variant="h3" numberOfLines={1} style={styles.title}>
            {challenge.title}
          </AppText>
          <Chip kind={participation.mode === 'league' ? 'league' : 'free'} />
        </View>
        <AppText variant="label" color="textMuted">
          {`${stateLabel} · Intentos ${attemptsUsedLabel(participation)} · ${result}`}
        </AppText>
        {participation.attempt_in_progress_id ? (
          <Button
            label="Continuar intento"
            size="md"
            onPress={() => onOpen(participation)}
            accessibilityHint={`Vuelve a tu intento en ${challenge.title}`}
          />
        ) : null}
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  body: { gap: space[2] },
  row: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  title: { flex: 1 },
});
