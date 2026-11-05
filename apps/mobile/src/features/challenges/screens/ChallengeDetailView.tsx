import {
  CircleCheck,
  Flag,
  Flame,
  Info,
  Lightbulb,
  ListChecks,
  ShieldCheck,
  Timer,
  Video,
} from 'lucide-react-native';
import { useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { AppText, Button, Chip, SegmentedTabs } from '@/shared/components';
import { borderWidth, colors, screenPadding, space } from '@/shared/theme';

import { ChallengeStats } from '../components/ChallengeStats';
import { DetailHero } from '../components/DetailHero';
import { InfoBlock } from '../components/InfoBlock';
import { difficultyLabel, disciplineLabel, durationLabel } from '../labels';
import type { ChallengeDetail } from '../types';

type DetailTab = 'description' | 'technique';

const TABS = [
  { key: 'description', label: 'Descripción' },
  { key: 'technique', label: 'Técnica' },
] as const;

export type ChallengeDetailViewProps = {
  challenge: ChallengeDetail;
  onBack: () => void;
};

/**
 * Detalle del reto (pantallas.md §3): foto, modalidad, cifras y reglas tal como las define la
 * API. La seguridad va en la pestaña principal, visible sin buscarla. «Comenzar reto» se activa
 * con la Liga y los intentos (Fase 3).
 */
export function ChallengeDetailView({ challenge, onBack }: ChallengeDetailViewProps) {
  const [tab, setTab] = useState<DetailTab>('description');

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <DetailHero imageUrl={challenge.image_url} onBack={onBack} />
        <View style={styles.content}>
          <Chip kind={challenge.league_eligible ? 'league' : 'soloFree'} />
          <AppText variant="h1" accessibilityRole="header">
            {challenge.title}
          </AppText>
          <AppText variant="label" color="textMuted">
            {`${disciplineLabel(challenge.discipline)} · ${difficultyLabel(challenge.difficulty)}`}
          </AppText>
          <AppText>{challenge.short_description}</AppText>
          <AppText variant="label" color="textMuted">
            {challenge.league_eligible
              ? 'Puedes jugarlo como reto de Liga (puntúa para el ranking) o como Libre. Lo eliges antes del primer intento.'
              : 'Reto solo libre: no puntúa para el ranking, pero te da diamantes, XP y récords.'}
          </AppText>
          <ChallengeStats {...challenge} />
          <SegmentedTabs
            options={TABS}
            selectedKey={tab}
            onChange={setTab}
            accessibilityLabel="Información del reto"
          />
          {tab === 'description' ? (
            <DescriptionTab challenge={challenge} />
          ) : (
            <TechniqueTab challenge={challenge} />
          )}
        </View>
      </ScrollView>
      <SafeAreaView edges={['bottom']} style={styles.footer}>
        <Button
          label="Comenzar reto"
          onPress={() => undefined}
          disabled
          fullWidth
          accessibilityHint="Disponible muy pronto"
        />
        <AppText variant="caption" color="textMuted" style={styles.centered}>
          Muy pronto podrás jugarlo.
        </AppText>
      </SafeAreaView>
    </View>
  );
}

function DescriptionTab({ challenge }: { challenge: ChallengeDetail }) {
  const timeLimit = challenge.metric.time_limit_seconds;
  return (
    <View style={styles.blocks}>
      <InfoBlock icon={Info} title="Formato" content={challenge.format} />
      {timeLimit ? (
        <InfoBlock icon={Timer} title="Tiempo" content={durationLabel(timeLimit)} />
      ) : null}
      <InfoBlock icon={CircleCheck} title="Qué cuenta" content={challenge.scoring} />
      <InfoBlock icon={Flag} title="Cuándo termina el intento" content={challenge.attempt_end} />
      {challenge.rules.length > 0 ? (
        <InfoBlock icon={ListChecks} title="Reglas" content={challenge.rules} />
      ) : null}
      <InfoBlock icon={Video} title="Validación" content={challenge.validation} />
      <InfoBlock icon={ShieldCheck} title="Seguridad" content={challenge.safety} />
    </View>
  );
}

function TechniqueTab({ challenge }: { challenge: ChallengeDetail }) {
  return (
    <View style={styles.blocks}>
      <InfoBlock icon={Flame} title="Calentamiento" content={challenge.warm_up} />
      <InfoBlock icon={Lightbulb} title="Técnica" content={challenge.technique} />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  scroll: { paddingBottom: space[6] },
  content: { paddingHorizontal: screenPadding, gap: space[3], marginTop: -space[6] },
  blocks: { gap: space[5], paddingTop: space[2] },
  footer: {
    paddingHorizontal: screenPadding,
    paddingTop: space[3],
    paddingBottom: space[3],
    gap: space[2],
    borderTopWidth: borderWidth.hairline,
    borderTopColor: colors.border,
    backgroundColor: colors.bg,
  },
  centered: { textAlign: 'center' },
});
