import type { IconName } from '@/shared/icons/registry';
import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { AppIcon, AppText, Button, type IconTint, Wordmark } from '@/shared/components';
import { colors, radius, screenPadding, sizes, space } from '@/shared/theme';

import { hasSeenOnboarding, markOnboardingSeen } from '../deviceFlags';

type Step = { icon: IconName; iconColor: IconTint; title: string; body: string };

/**
 * Onboarding (pantallas.md §0). Sin números de negocio en el texto: el móvil no conoce aún los
 * huecos de Liga (los decide el backend), así que no se promete una cifra.
 */
export const ONBOARDING_STEPS: Step[] = [
  {
    icon: 'challenges',
    iconColor: 'primary',
    title: 'Retos reales. Resultados medibles.',
    body: 'Triples, toques, flexiones, sprints… Graba tu intento, mídelo y compáralo. Tus retos de Liga semanales cuentan para el ranking.',
  },
  {
    icon: 'trophy',
    iconColor: 'ranking',
    title: 'Compite cada mes',
    body: 'Sube en el ranking mensual, mira tu histórico y pica a tus amigos en su propio ranking.',
  },
  {
    icon: 'safety',
    iconColor: 'primary',
    title: 'Aquí gana quien lo hace mejor',
    body: 'Pagar no te sube en el ranking. Los puntos solo se ganan compitiendo.',
  },
];

const LAST_STEP = ONBOARDING_STEPS.length - 1;
const WORDMARK_WIDTH = 160;

export function WelcomeScreen() {
  const router = useRouter();
  const [stepIndex, setStepIndex] = useState(0);

  // Quien ya vio el onboarding va directo al último paso (crear cuenta / entrar).
  useEffect(() => {
    let active = true;
    hasSeenOnboarding().then((seen) => {
      if (active && seen) setStepIndex(LAST_STEP);
    });
    return () => {
      active = false;
    };
  }, []);

  const step = ONBOARDING_STEPS[stepIndex] ?? ONBOARDING_STEPS[0];
  const icon = step?.icon ?? 'challenges';
  const isLast = stepIndex === LAST_STEP;

  const finish = (route: '/sign-up' | '/sign-in') => {
    void markOnboardingSeen();
    router.push(route);
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <View style={styles.header}>
        <Wordmark width={WORDMARK_WIDTH} />
        {!isLast ? (
          <Button
            label="Saltar"
            variant="ghost"
            size="md"
            onPress={() => setStepIndex(LAST_STEP)}
          />
        ) : null}
      </View>

      <View style={styles.body} accessibilityLiveRegion="polite">
        <View style={styles.iconCircle}>
          <AppIcon
            name={icon}
            variant="reward"
            size="xl"
            container={step?.iconColor ?? 'primary'}
          />
        </View>
        <AppText variant="h1" accessibilityRole="header" style={styles.centered}>
          {step?.title}
        </AppText>
        <AppText color="textMuted" style={styles.centered}>
          {step?.body}
        </AppText>
        <AppText variant="caption" color="textMuted">
          {`Paso ${stepIndex + 1} de ${ONBOARDING_STEPS.length}`}
        </AppText>
      </View>

      <View style={styles.footer}>
        <View
          style={styles.dots}
          accessibilityElementsHidden
          importantForAccessibility="no-hide-descendants"
        >
          {ONBOARDING_STEPS.map((item, index) => (
            <View key={item.title} style={[styles.dot, index === stepIndex && styles.dotActive]} />
          ))}
        </View>
        {isLast ? (
          <>
            <Button label="Crear cuenta" onPress={() => finish('/sign-up')} fullWidth />
            <Button
              label="Ya tengo cuenta"
              variant="secondary"
              onPress={() => finish('/sign-in')}
              fullWidth
            />
          </>
        ) : (
          <Button label="Siguiente" onPress={() => setStepIndex(stepIndex + 1)} fullWidth />
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: colors.bg, paddingHorizontal: screenPadding },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    minHeight: sizes.touchMin,
  },
  body: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: space[4] },
  iconCircle: {
    width: sizes.avatarLg + space[6],
    height: sizes.avatarLg + space[6],
    borderRadius: radius.full,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  centered: { textAlign: 'center' },
  footer: { gap: space[3], paddingBottom: space[6] },
  dots: { flexDirection: 'row', justifyContent: 'center', gap: space[1], marginBottom: space[2] },
  dot: {
    width: sizes.dot,
    height: sizes.dot,
    borderRadius: radius.full,
    backgroundColor: colors.secondary,
  },
  dotActive: { width: sizes.dotActive, backgroundColor: colors.primary },
});
