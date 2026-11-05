import { ChevronRight } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText, Card, Photo } from '@/shared/components';
import { colors, iconSize, radius, sizes, space } from '@/shared/theme';

import { describeChallenge } from '../describe';
import type { ChallengeSummary } from '../types';
import { ChallengeChips } from './ChallengeChips';

export type ChallengeCardProps = {
  challenge: ChallengeSummary;
  onPress: () => void;
};

/** Tarjeta de reto para listas: foto a la izquierda, título, descripción, chips y chevron. */
export function ChallengeCard({ challenge, onPress }: ChallengeCardProps) {
  return (
    <Card
      padded={false}
      onPress={onPress}
      accessibilityLabel={describeChallenge(challenge)}
      accessibilityHint="Abre el reto"
    >
      <View style={styles.row}>
        <Photo source={{ uri: challenge.image_url }} style={styles.thumb} />
        <View style={styles.body}>
          <AppText variant="h3" numberOfLines={1}>
            {challenge.title}
          </AppText>
          <AppText variant="label" color="textMuted" numberOfLines={2}>
            {challenge.short_description}
          </AppText>
          <ChallengeChips {...challenge} />
        </View>
        <ChevronRight size={iconSize.md} color={colors.textMuted} style={styles.chevron} />
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'stretch' },
  thumb: {
    width: sizes.cardThumb,
    minHeight: sizes.cardThumb,
    borderTopLeftRadius: radius.lg,
    borderBottomLeftRadius: radius.lg,
  },
  body: { flex: 1, gap: space[1], padding: space[3] },
  chevron: { alignSelf: 'center', marginRight: space[3] },
});
