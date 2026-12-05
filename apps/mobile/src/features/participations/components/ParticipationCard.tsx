import { StyleSheet, View } from 'react-native';

import { pointsGainLabel, standingLabel } from '@/features/ranking/format';
import { AppText, Button, Card, Chip } from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

import { formatResult, participationStateLabel } from '../format';
import type { Participation } from '../types';

export type ParticipationCardProps = {
  participation: Participation;
  onOpen: (participation: Participation) => void;
};

/** «En marcha · te quedan 2 intentos · 1 por validar». */
export function participationProgressLabel(participation: Participation): string {
  const parts = [participationStateLabel(participation.state)];
  const left = Math.max(participation.max_attempts - participation.attempts_used, 0);
  if (participation.state === 'active') {
    parts.push(left === 0 ? 'sin intentos' : `te quedan ${pluralize(left, 'intento', 'intentos')}`);
  }
  const pending = participation.attempts.filter((a) => a.validation_status === 'pending').length;
  if (pending > 0) parts.push(`${formatNumber(pending)} por validar`);
  return parts.join(' · ');
}

/**
 * Participación en «Mis retos»: reto, modalidad, mejor marca validada, puesto y puntos en el reto
 * esta semana (Liga, ADR 0011), intentos que quedan y validaciones pendientes. Con un intento en
 * curso ofrece siempre «Continuar intento».
 */
export function ParticipationCard({ participation, onOpen }: ParticipationCardProps) {
  const { challenge, best_result: best } = participation;
  const mark =
    best === null
      ? 'Sin marca validada'
      : formatResult(best, participation.metric_kind, challenge.unit_label);
  const progress = participationProgressLabel(participation);
  const { league_rank: rank, league_field_size: field, league_points: points } = participation;
  const standing =
    rank != null && field != null && points != null
      ? `${standingLabel(rank, field)} · ${pointsGainLabel(points)}`
      : null;

  return (
    <Card
      onPress={() => onOpen(participation)}
      accessibilityLabel={
        `${challenge.title}. ${participation.mode === 'league' ? 'Reto de Liga' : 'Reto Libre'}. ` +
        `${progress}. Mejor marca: ${mark}.` +
        (standing ? ` Vas ${standing} esta semana.` : '')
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
        <View style={styles.result}>
          <AppText
            variant={best === null ? 'label' : 'h2'}
            color={best === null ? 'textMuted' : 'text'}
            tabular
          >
            {mark}
          </AppText>
          {standing ? (
            <AppText variant="bodyStrong" color="ranking" tabular testID="participation-standing">
              {standing}
            </AppText>
          ) : null}
        </View>
        <AppText variant="label" color="textMuted">
          {progress}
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
  result: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    gap: space[2],
  },
});
