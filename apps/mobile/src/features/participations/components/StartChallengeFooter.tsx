import { useRouter } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import type { ChallengeDetail } from '@/features/challenges/types';
import { failedWithoutData } from '@/shared/api/queryState';
import { AppText, Button } from '@/shared/components';
import { space } from '@/shared/theme';

import { useChallengeAvailability } from '../api';
import type { Participation } from '../types';
import { ConfirmParticipationSheet, freeReason, leagueReason } from './ConfirmParticipationSheet';

export type StartChallengeFooterProps = { challenge: ChallengeDetail };

/**
 * Acción principal del detalle según lo que decide la API (`/availability`):
 * - con un intento en curso: «Continuar intento» (siempre visible, ajuste 9 de la Fase 3);
 * - con una participación abierta sin intento en curso: «Continuar reto»;
 * - si se puede empezar: «Comenzar reto» abre la confirmación Liga/Libre;
 * - si no: botón desactivado con el motivo en claro.
 * Un solo botón primario visible (nemea-design).
 */
export function StartChallengeFooter({ challenge }: StartChallengeFooterProps) {
  const router = useRouter();
  const availability = useChallengeAvailability(challenge.id);
  const [confirming, setConfirming] = useState(false);
  const openParticipation = (participation: Participation) =>
    router.push({ pathname: '/participations/[id]', params: { id: participation.id } });

  if (availability.isPending) {
    return <Button label="Comenzar reto" onPress={() => undefined} loading fullWidth />;
  }
  if (failedWithoutData(availability) || !availability.data) {
    return (
      <View style={styles.column}>
        <AppText variant="caption" color="textMuted" style={styles.centered}>
          No hemos podido comprobar si puedes empezar este reto.
        </AppText>
        <Button
          label="Reintentar"
          variant="secondary"
          onPress={() => void availability.refetch()}
          fullWidth
        />
      </View>
    );
  }

  const data = availability.data;
  const inProgress = data.open_participations.find((p) => p.attempt_in_progress_id !== null);
  const open = inProgress ?? data.open_participations[0];
  const canStart = data.league.available || data.free.available;

  return (
    <View style={styles.column}>
      {open ? (
        <Button
          label={inProgress ? 'Continuar intento' : 'Continuar reto'}
          onPress={() => openParticipation(open)}
          fullWidth
          accessibilityHint={open.mode === 'league' ? 'Tu reto de Liga' : 'Tu reto Libre'}
        />
      ) : null}
      {canStart ? (
        <Button
          label={open ? 'Empezar en otra modalidad' : 'Comenzar reto'}
          variant={open ? 'secondary' : 'primary'}
          onPress={() => setConfirming(true)}
          fullWidth
        />
      ) : null}
      {!open && !canStart ? (
        <>
          <Button label="Comenzar reto" onPress={() => undefined} disabled fullWidth />
          <AppText variant="caption" color="textMuted" style={styles.centered}>
            {challenge.league_eligible ? leagueReason(data) : freeReason(data.free.reason, data)}
          </AppText>
        </>
      ) : null}
      <ConfirmParticipationSheet
        visible={confirming}
        challenge={challenge}
        availability={data}
        onClose={() => setConfirming(false)}
        onCreated={(participation) => {
          setConfirming(false);
          openParticipation(participation);
        }}
        onOpenGuide={() => {
          setConfirming(false);
          router.push({ pathname: '/guide', params: { section: 'league' } });
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  column: { gap: space[2] },
  centered: { textAlign: 'center' },
});
