import { useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { InfoBlock } from '@/features/challenges/components/InfoBlock';
import type { ChallengeDetail } from '@/features/challenges/types';
import { isApiError } from '@/shared/api/errors';
import { AppText, Button } from '@/shared/components';
import { borderWidth, colors, radius, screenPadding, space } from '@/shared/theme';
import { formatWeekday } from '@/shared/util/date';
import { formatNumber, pluralize } from '@/shared/util/format';

import { useCreateParticipation } from '../api';
import { useIntentKey } from '../idempotency';
import type { ChallengeAvailability, Participation, ParticipationMode } from '../types';

export type ConfirmParticipationSheetProps = {
  visible: boolean;
  challenge: ChallengeDetail;
  availability: ChallengeAvailability;
  onClose: () => void;
  onCreated: (participation: Participation) => void;
  /** «¿Cómo funciona la Liga?»: abre la guía (el contenedor cierra la hoja y navega). */
  onOpenGuide?: () => void;
};

/**
 * Elegir Liga o Libre antes del primer intento (R1). Explica en claro la regla irreversible de la
 * Liga (nemea-design §9) y muestra calentamiento y seguridad del reto (datos del catálogo).
 * Se monta al abrirse: así cada apertura es una intención con su clave de idempotencia.
 */
export function ConfirmParticipationSheet({
  visible,
  onClose,
  ...props
}: ConfirmParticipationSheetProps) {
  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        {visible ? <SheetBody onClose={onClose} {...props} /> : null}
      </View>
    </Modal>
  );
}

function SheetBody({
  challenge,
  availability,
  onClose,
  onCreated,
  onOpenGuide,
}: Omit<ConfirmParticipationSheetProps, 'visible'>) {
  const { league, free } = availability;
  const [mode, setMode] = useState<ParticipationMode>(league.available ? 'league' : 'free');
  const { key } = useIntentKey();
  const create = useCreateParticipation();
  const remaining = availability.league_slots_total - availability.league_slots_used;

  const confirm = () =>
    create.mutate(
      { challengeId: challenge.id, mode, idempotencyKey: key },
      { onSuccess: onCreated },
    );

  return (
    <SafeAreaView edges={['bottom']} style={styles.sheet}>
      <ScrollView contentContainerStyle={styles.content}>
        <AppText variant="h2" accessibilityRole="header">
          ¿Cómo quieres jugarlo?
        </AppText>
        <AppText color="textMuted">{challenge.title}</AppText>
        <View accessibilityRole="radiogroup" style={styles.options}>
          <ModeOption
            title="Reto de Liga"
            description={
              `Puntúa para el ranking. Consume 1 de tus ${availability.league_slots_total} ` +
              `huecos semanales y no se puede deshacer. Te quedan ${remaining}. ` +
              entryCostLine(availability)
            }
            unavailableReason={league.available ? null : leagueReason(availability)}
            selected={mode === 'league'}
            onSelect={() => setMode('league')}
          />
          <ModeOption
            title="Libre"
            description={
              'No puntúa para el ranking y no gasta huecos: juégalo cuando quieras. ' +
              entryCostLine(availability)
            }
            unavailableReason={free.available ? null : freeReason(free.reason, availability)}
            selected={mode === 'free'}
            onSelect={() => setMode('free')}
          />
        </View>
        {onOpenGuide ? (
          <Button
            label="¿Cómo funciona la Liga?"
            variant="ghost"
            size="md"
            icon="help"
            onPress={onOpenGuide}
          />
        ) : null}
        <InfoBlock icon="warmUp" title="Calentamiento" content={challenge.warm_up} />
        <InfoBlock icon="safety" title="Seguridad" content={challenge.safety} />
        {create.isError ? (
          <AppText color="danger" accessibilityLiveRegion="polite">
            {isApiError(create.error)
              ? create.error.message
              : 'No hemos podido empezar el reto. Inténtalo de nuevo.'}
          </AppText>
        ) : null}
      </ScrollView>
      <View style={styles.actions}>
        <Button
          label={mode === 'league' ? 'Usar como reto de Liga' : 'Empezar en Libre'}
          onPress={confirm}
          loading={create.isPending}
          disabled={mode === 'league' ? !league.available : !free.available}
          fullWidth
        />
        <Button label="Cancelar" variant="ghost" onPress={onClose} fullWidth />
      </View>
    </SafeAreaView>
  );
}

function ModeOption({
  title,
  description,
  unavailableReason,
  selected,
  onSelect,
}: {
  title: string;
  description: string;
  unavailableReason: string | null;
  selected: boolean;
  onSelect: () => void;
}) {
  const disabled = unavailableReason !== null;
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityState={{ checked: selected, disabled }}
      accessibilityLabel={title}
      accessibilityHint={unavailableReason ?? description}
      disabled={disabled}
      onPress={onSelect}
      style={[styles.option, selected && !disabled && styles.optionSelected]}
    >
      <AppText variant="bodyStrong" color={disabled ? 'textMuted' : 'text'}>
        {title}
      </AppText>
      <AppText variant="label" color="textMuted">
        {unavailableReason ?? description}
      </AppText>
    </Pressable>
  );
}

/** Motivo en claro de por qué no se puede jugar como Liga (lo decide la API). */
export function leagueReason(availability: ChallengeAvailability): string {
  switch (availability.league.reason) {
    case 'slots_exhausted':
      return (
        `Has usado tus ${availability.league_slots_total} retos de Liga de esta semana. ` +
        `Se reinician el ${formatWeekday(availability.league_resets_at)}.`
      );
    case 'already_used_this_week':
      return 'Ya has usado este reto como Liga esta semana.';
    case 'not_eligible':
      return 'Este reto es solo libre: no puntúa para el ranking.';
    case 'challenge_unavailable':
      return 'Este reto ya no admite participaciones nuevas.';
    case 'insufficient_coins':
      return (
        `Necesitas ${pluralize(availability.entry_cost_coins, 'moneda', 'monedas')} y tienes ` +
        `${formatNumber(availability.coins)}. Cada lunes recibes monedas nuevas.`
      );
    default:
      return 'No está disponible como Liga ahora mismo.';
  }
}

/**
 * Coste de una entrada, de Liga (R11) o Libre (R13): ambas se pagan de tus monedas. Las
 * monedas semanales cubren de sobra tus 3 entradas de Liga.
 */
export function entryCostLine(availability: ChallengeAvailability): string {
  const cost = availability.entry_cost_coins;
  if (cost <= 0) return 'Entrada gratuita.';
  return (
    `Entrada: ${pluralize(cost, 'moneda', 'monedas')} ` +
    `(tienes ${formatNumber(availability.coins)}).`
  );
}

export function freeReason(
  reason: string | null | undefined,
  availability?: Pick<ChallengeAvailability, 'entry_cost_coins' | 'coins'>,
): string {
  switch (reason) {
    case 'insufficient_coins':
      return availability
        ? `Necesitas ${pluralize(availability.entry_cost_coins, 'moneda', 'monedas')} y tienes ` +
            `${formatNumber(availability.coins)}. Las ganas validando retos cada semana.`
        : 'No tienes monedas suficientes para jugarlo en Libre.';
    case 'participation_active':
      return 'Ya lo tienes en marcha en Libre: termínalo antes de empezar otro.';
    case 'challenge_unavailable':
      return 'Este reto ya no admite participaciones nuevas.';
    default:
      return 'No está disponible en Libre ahora mismo.';
  }
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: colors.overlay },
  sheet: {
    maxHeight: '90%',
    backgroundColor: colors.bg,
    borderTopLeftRadius: radius.hero,
    borderTopRightRadius: radius.hero,
  },
  content: { padding: screenPadding, gap: space[4] },
  options: { gap: space[3] },
  option: {
    gap: space[1],
    padding: space[4],
    borderRadius: radius.lg,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  optionSelected: { borderColor: colors.primary, backgroundColor: colors.primarySoft },
  actions: { paddingHorizontal: screenPadding, paddingBottom: space[3], gap: space[2] },
});
