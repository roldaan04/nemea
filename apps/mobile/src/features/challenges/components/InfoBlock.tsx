import type { LucideIcon } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText } from '@/shared/components';
import { colors, iconSize, space } from '@/shared/theme';

export type InfoBlockProps = {
  icon: LucideIcon;
  title: string;
  /** Texto corrido o lista de puntos. */
  content: string | readonly string[];
};

/** Fila de información del detalle: icono, título (encabezado accesible) y texto o lista. */
export function InfoBlock({ icon: Icon, title, content }: InfoBlockProps) {
  return (
    <View style={styles.row}>
      <Icon size={iconSize.md} color={colors.primary} accessibilityElementsHidden />
      <View style={styles.body}>
        <AppText variant="bodyStrong" accessibilityRole="header">
          {title}
        </AppText>
        {typeof content === 'string' ? (
          <AppText color="textMuted">{content}</AppText>
        ) : (
          content.map((item) => (
            <AppText key={item} color="textMuted">
              {`•  ${item}`}
            </AppText>
          ))
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: space[3] },
  body: { flex: 1, gap: space[1] },
});
