import { useLocalSearchParams, useRouter } from 'expo-router';
import { useRef, type ComponentRef, type ReactNode } from 'react';
import { type ScrollView, StyleSheet, View } from 'react-native';

import { useAchievements } from '@/features/wallet/api';
import { failedWithoutData } from '@/shared/api/queryState';
import { AppIcon, AppText, Card, ErrorState, Screen, Skeleton } from '@/shared/components';
import { APP_NAME } from '@/shared/brand';
import { sizes, space } from '@/shared/theme';
import { formatNumber, NBSP } from '@/shared/util/format';

import { useGameRules } from '../api';
import { guideSections, isGuideSectionKey, type GuideSection } from '../content';

const SKELETON_CARDS = 3;

/**
 * «Cómo funciona» (accesible desde Perfil y desde enlaces «¿Cómo funciona?»): qué es la app, Liga,
 * intentos, puntos, XP, logros, monedas, diamantes, Premium y social, con las cifras de `GET /rules`.
 * `?section=league` abre la guía en esa sección.
 */
export function GuideScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ section?: string }>();
  const rules = useGameRules();
  const achievements = useAchievements();
  const scroll = useRef<ComponentRef<typeof ScrollView>>(null);
  const target = isGuideSectionKey(params.section) ? params.section : null;
  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/profile'));
  const title = `Cómo funciona ${APP_NAME}`;

  if (rules.isPending) {
    return (
      <Screen title={title} onBack={goBack}>
        <View accessible accessibilityRole="progressbar" accessibilityLabel="Cargando la guía">
          {Array.from({ length: SKELETON_CARDS }, (_, index) => (
            <Skeleton
              key={index}
              width="100%"
              height={sizes.slotCardHeight}
              radius="lg"
              style={styles.skeleton}
            />
          ))}
        </View>
      </Screen>
    );
  }

  if (failedWithoutData(rules) || !rules.data) {
    return (
      <Screen title={title} onBack={goBack}>
        <ErrorState
          message="No hemos podido cargar la guía. Comprueba tu conexión."
          onRetry={() => void rules.refetch()}
        />
      </Screen>
    );
  }

  const sections = guideSections(rules.data);
  return (
    <Screen title={title} onBack={goBack} scrollRef={scroll}>
      <AppText color="textMuted">
        Todo lo que necesitas saber para competir. Vuelve aquí cuando quieras desde tu perfil.
      </AppText>
      {sections.map((section) => (
        <View
          key={section.key}
          onLayout={(event) => {
            if (section.key === target) {
              scroll.current?.scrollTo({ y: event.nativeEvent.layout.y, animated: false });
            }
          }}
        >
          <SectionCard section={section}>
            {section.key === 'achievements' && achievements.data ? (
              <View style={styles.achievements}>
                {achievements.data.map((achievement) => (
                  <View key={achievement.key} style={styles.achievement}>
                    <AppText variant="bodyStrong">{achievement.title}</AppText>
                    <AppText color="textMuted">
                      {achievement.description} · {formatNumber(achievement.reward_xp)}
                      {NBSP}XP
                      {achievement.unlocked_at ? ' · conseguido' : ''}
                    </AppText>
                  </View>
                ))}
              </View>
            ) : null}
            {section.key === 'achievements' && failedWithoutData(achievements) ? (
              <AppText color="textMuted">Los verás en tu perfil, en «Logros».</AppText>
            ) : null}
          </SectionCard>
        </View>
      ))}
    </Screen>
  );
}

function SectionCard({ section, children }: { section: GuideSection; children?: ReactNode }) {
  return (
    <Card style={styles.card}>
      <View style={styles.heading}>
        <AppIcon name={section.icon} variant="reward" container={section.tint} size="md" />
        <AppText variant="h3" accessibilityRole="header" style={styles.flex}>
          {section.title}
        </AppText>
      </View>
      {section.paragraphs.map((paragraph) => (
        <AppText key={paragraph}>{paragraph}</AppText>
      ))}
      {children}
    </Card>
  );
}

const styles = StyleSheet.create({
  skeleton: { marginBottom: space[3] },
  card: { gap: space[3] },
  heading: { flexDirection: 'row', alignItems: 'center', gap: space[3] },
  flex: { flex: 1 },
  achievements: { gap: space[3] },
  achievement: { gap: space[1] },
});
