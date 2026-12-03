import type { Ref } from 'react';
import { StyleSheet, View } from 'react-native';

import { AppText, Lambda, Wordmark } from '@/shared/components';
import { APP_SLOGAN_PARTS } from '@/shared/brand';
import { borderWidth, colors, radius, space } from '@/shared/theme';

import type { CardRef } from './capture';
import type { SharedResult } from './message';

const WORDMARK_WIDTH = 120;
const WATERMARK_WIDTH = 28;

/**
 * Pieza compartible de un resultado validado (R29, nemea-design §8): fondo de marca, cifra
 * grande y wordmark. Es lo que se captura como imagen; `collapsable={false}` para que Android
 * conserve la vista al capturarla.
 */
export function ShareCard({
  result,
  displayName,
  cardRef,
}: {
  result: SharedResult;
  displayName: string;
  cardRef?: Ref<CardRef>;
}) {
  return (
    <View ref={cardRef} collapsable={false} style={styles.card} testID="share-card">
      <Wordmark width={WORDMARK_WIDTH} />
      <AppText variant="label" color="textMuted" style={styles.center}>
        {result.challengeTitle}
      </AppText>
      <AppText
        variant="display"
        tabular
        style={styles.center}
        adjustsFontSizeToFit
        numberOfLines={1}
      >
        {result.result}
      </AppText>
      <AppText variant="bodyStrong" style={styles.center}>
        {displayName} · @{result.username}
      </AppText>
      <AppText variant="label" style={styles.center}>
        {APP_SLOGAN_PARTS.slice(0, -1).join(' ')}{' '}
        <AppText variant="label" color="primary">
          {APP_SLOGAN_PARTS[APP_SLOGAN_PARTS.length - 1]}
        </AppText>
      </AppText>
      <View style={styles.watermark}>
        <Lambda width={WATERMARK_WIDTH} decorative />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    alignItems: 'center',
    gap: space[3],
    paddingVertical: space[8],
    paddingHorizontal: space[6],
    borderRadius: radius.hero,
    backgroundColor: colors.bg,
    borderWidth: borderWidth.strong,
    borderColor: colors.primary,
  },
  center: { textAlign: 'center' },
  watermark: { position: 'absolute', right: space[4], bottom: space[4], opacity: 0.5 },
});
