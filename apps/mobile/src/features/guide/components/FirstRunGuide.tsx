import { StyleSheet, View } from 'react-native';

import { AppIcon, AppText, Button, Card } from '@/shared/components';
import { space } from '@/shared/theme';
import { pluralize } from '@/shared/util/format';
import type { IconName } from '@/shared/icons/registry';

export type FirstRunGuideProps = {
  /** Huecos de Liga por semana (de la API); nulo mientras carga. */
  leagueSlots: number | null;
  onStart: () => void;
  onOpenGuide: () => void;
  onDismiss: () => void;
};

/**
 * Guía de primera entrada en Inicio: tres pasos y un único CTA hacia el primer reto de Liga.
 * Desaparece al empezar a jugar o al pulsar «Saltar».
 */
export function FirstRunGuide({
  leagueSlots,
  onStart,
  onOpenGuide,
  onDismiss,
}: FirstRunGuideProps) {
  const slots = leagueSlots ? pluralize(leagueSlots, 'reto', 'retos') : 'unos retos';
  const steps: { icon: IconName; text: string }[] = [
    { icon: 'trophy', text: `Cada semana tienes ${slots} de Liga que puntúan para el ranking.` },
    { icon: 'video', text: 'Graba tu intento con la app y un revisor lo valida.' },
    { icon: 'ranking', text: 'Tu mejor marca te da puntos, XP y diamantes. A por el podio.' },
  ];
  return (
    <Card style={styles.card}>
      <AppText variant="overline" color="primary">
        Empieza aquí
      </AppText>
      <AppText variant="h2" accessibilityRole="header">
        Así se juega
      </AppText>
      {steps.map((step, index) => (
        <View key={step.icon} style={styles.step}>
          <AppIcon name={step.icon} variant="reward" container="primary" size="sm" />
          <AppText style={styles.flex}>
            <AppText variant="bodyStrong">{index + 1}. </AppText>
            {step.text}
          </AppText>
        </View>
      ))}
      <Button label="Elige tu primer reto de Liga" icon="challenges" onPress={onStart} fullWidth />
      <View style={styles.secondary}>
        <Button label="Ver la guía completa" variant="ghost" size="md" onPress={onOpenGuide} />
        <Button label="Saltar" variant="ghost" size="md" onPress={onDismiss} />
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  card: { gap: space[3] },
  step: { flexDirection: 'row', alignItems: 'center', gap: space[3] },
  flex: { flex: 1 },
  secondary: { flexDirection: 'row', justifyContent: 'space-between', flexWrap: 'wrap' },
});
