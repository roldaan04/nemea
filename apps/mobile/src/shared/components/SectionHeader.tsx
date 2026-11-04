import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';

import { space } from '@/shared/theme';

import { AppText } from './AppText';

export type SectionHeaderProps = {
  title: string;
  /** Elemento a la derecha: contador, enlace «Ver todos ›»… */
  accessory?: ReactNode;
};

/** Cabecera de sección: título h3 (anunciado como encabezado) y accesorio opcional. */
export function SectionHeader({ title, accessory }: SectionHeaderProps) {
  return (
    <View style={styles.row}>
      <AppText variant="h3" accessibilityRole="header" style={styles.title}>
        {title}
      </AppText>
      {accessory}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  title: { flex: 1 },
});
