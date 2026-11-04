import { ChevronRight } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { ChallengeCard } from '@/features/challenges/components/ChallengeCard';
import type { ChallengeSummary } from '@/features/challenges/types';
import { Button, SectionHeader } from '@/shared/components';
import { space } from '@/shared/theme';

export type RecommendedSectionProps = {
  challenges: ChallengeSummary[];
  onOpenChallenge: (id: string) => void;
  onSeeAll: () => void;
};

/** «Retos recomendados» con enlace a todo el catálogo. */
export function RecommendedSection({
  challenges,
  onOpenChallenge,
  onSeeAll,
}: RecommendedSectionProps) {
  if (challenges.length === 0) return null;

  return (
    <View style={styles.section}>
      <SectionHeader
        title="Retos recomendados"
        accessory={
          <Button
            label="Ver todos"
            variant="ghost"
            size="md"
            icon={ChevronRight}
            iconPosition="end"
            onPress={onSeeAll}
            accessibilityHint="Abre el catálogo de retos"
          />
        }
      />
      {challenges.map((challenge) => (
        <ChallengeCard
          key={challenge.id}
          challenge={challenge}
          onPress={() => onOpenChallenge(challenge.id)}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[3] },
});
