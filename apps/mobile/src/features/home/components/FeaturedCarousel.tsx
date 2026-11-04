import { useState } from 'react';
import {
  FlatList,
  StyleSheet,
  View,
  type LayoutChangeEvent,
  type NativeScrollEvent,
  type NativeSyntheticEvent,
} from 'react-native';

import { ChallengeHero } from '@/features/challenges/components/ChallengeHero';
import type { ChallengeSummary } from '@/features/challenges/types';
import { colors, radius, sizes, space } from '@/shared/theme';

export type FeaturedCarouselProps = {
  challenges: ChallengeSummary[];
  onOpenChallenge: (id: string) => void;
  showCta: boolean;
};

/** Carrusel paginado de retos destacados con indicador de puntos. */
export function FeaturedCarousel({ challenges, onOpenChallenge, showCta }: FeaturedCarouselProps) {
  const [width, setWidth] = useState(0);
  const [activeIndex, setActiveIndex] = useState(0);

  const onLayout = (event: LayoutChangeEvent) => setWidth(event.nativeEvent.layout.width);
  const onScrollEnd = (event: NativeSyntheticEvent<NativeScrollEvent>) => {
    if (width > 0) setActiveIndex(Math.round(event.nativeEvent.contentOffset.x / width));
  };

  return (
    <View testID="featured-carousel" onLayout={onLayout} style={styles.container}>
      {width > 0 ? (
        <FlatList
          data={challenges}
          keyExtractor={(item) => item.id}
          horizontal
          pagingEnabled
          showsHorizontalScrollIndicator={false}
          onMomentumScrollEnd={onScrollEnd}
          getItemLayout={(_, index) => ({ length: width, offset: width * index, index })}
          renderItem={({ item, index }) => (
            <ChallengeHero
              challenge={item}
              width={width}
              showCta={showCta}
              position={{ index, total: challenges.length }}
              onPress={() => onOpenChallenge(item.id)}
            />
          )}
        />
      ) : (
        <View style={styles.placeholder} />
      )}
      {challenges.length > 1 ? (
        <View
          style={styles.dots}
          accessibilityElementsHidden
          importantForAccessibility="no-hide-descendants"
        >
          {challenges.map((challenge, index) => (
            <View
              key={challenge.id}
              style={[styles.dot, index === activeIndex && styles.dotActive]}
            />
          ))}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: space[3] },
  placeholder: { height: sizes.heroHeight },
  dots: { flexDirection: 'row', justifyContent: 'center', gap: space[1] },
  dot: {
    width: sizes.dot,
    height: sizes.dot,
    borderRadius: radius.full,
    backgroundColor: colors.secondary,
  },
  dotActive: { width: sizes.dotActive, backgroundColor: colors.primary },
});
