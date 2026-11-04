import { StyleSheet, View } from 'react-native';

import { Skeleton } from '@/shared/components';
import { sizes, space, typography } from '@/shared/theme';

const SLOT_KEYS = ['slot-a', 'slot-b', 'slot-c'];

/** Estado de carga de Inicio con la misma silueta que el contenido real. */
export function HomeSkeleton() {
  return (
    <View
      style={styles.container}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel="Cargando tu inicio"
    >
      <View style={styles.row}>
        <Skeleton width={sizes.avatarMd} height={sizes.avatarMd} radius="full" />
        <View style={styles.fill}>
          <Skeleton width="50%" height={typography.bodyStrong.lineHeight} />
          <Skeleton width="30%" height={typography.label.lineHeight} />
        </View>
      </View>
      <Skeleton width="100%" height={sizes.heroHeight} radius="hero" />
      <Skeleton width="60%" height={typography.h3.lineHeight} />
      <View style={styles.row}>
        {SLOT_KEYS.map((key) => (
          <View key={key} style={styles.fill}>
            <Skeleton width="100%" height={sizes.slotCardHeight} radius="lg" />
          </View>
        ))}
      </View>
      <Skeleton width="100%" height={sizes.cardThumb} radius="lg" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: space[5], paddingTop: space[3] },
  row: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  fill: { flex: 1, gap: space[2] },
});
