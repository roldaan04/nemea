import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colors, screenPadding, space } from '@/shared/theme';

import { AppText } from './AppText';

export type ScreenProps = {
  children: ReactNode;
  /** Título de pantalla de tab (h1). Las tabs no llevan flecha atrás. */
  title?: string;
  /** `false` para pantallas que gestionan su propio scroll (listas virtualizadas). */
  scroll?: boolean;
};

/** Contenedor de pantalla: zona segura superior, fondo `bg` y margen lateral de tokens. */
export function Screen({ children, title, scroll = true }: ScreenProps) {
  const header = title ? (
    <AppText variant="h1" accessibilityRole="header" style={styles.title}>
      {title}
    </AppText>
  ) : null;

  return (
    <SafeAreaView edges={['top']} style={styles.safeArea}>
      {scroll ? (
        <ScrollView contentContainerStyle={styles.content}>
          {header}
          {children}
        </ScrollView>
      ) : (
        <View style={[styles.content, styles.fill]}>
          {header}
          {children}
        </View>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: colors.bg },
  content: { paddingHorizontal: screenPadding, paddingBottom: space[6], gap: space[4] },
  fill: { flex: 1 },
  title: { paddingTop: space[4] },
});
