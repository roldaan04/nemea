import { ArrowLeft } from 'lucide-react-native';
import type { ReactNode } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colors, iconSize, screenPadding, sizes, space } from '@/shared/theme';

import { AppText } from './AppText';

export type ScreenProps = {
  children: ReactNode;
  /** Título de pantalla de tab (h1). Las tabs no llevan flecha atrás. */
  title?: string;
  /** `false` para pantallas que gestionan su propio scroll (listas virtualizadas). */
  scroll?: boolean;
  /** Formularios: evita que el teclado tape los campos y el botón. */
  keyboardAware?: boolean;
  /** «Tira para actualizar» (solo con `scroll`). */
  refresh?: { refreshing: boolean; onRefresh: () => void };
  /** Pantallas de pila (no tabs): flecha atrás sobre el título. */
  onBack?: () => void;
};

/** Contenedor de pantalla: zona segura superior, fondo `bg` y margen lateral de tokens. */
export function Screen({
  children,
  title,
  scroll = true,
  keyboardAware = false,
  refresh,
  onBack,
}: ScreenProps) {
  const back = onBack ? (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Volver"
      onPress={onBack}
      hitSlop={space[2]}
      style={styles.back}
    >
      <ArrowLeft size={iconSize.lg} color={colors.text} />
    </Pressable>
  ) : null;
  const titleText = title ? (
    <AppText variant="h1" accessibilityRole="header" style={!onBack && styles.title}>
      {title}
    </AppText>
  ) : null;
  const header =
    back || titleText ? (
      <>
        {back}
        {titleText}
      </>
    ) : null;

  const body = scroll ? (
    <ScrollView
      testID="screen-scroll"
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
      refreshControl={
        refresh ? (
          <RefreshControl
            refreshing={refresh.refreshing}
            onRefresh={refresh.onRefresh}
            tintColor={colors.primary}
            colors={[colors.primary]}
            progressBackgroundColor={colors.surface}
          />
        ) : undefined
      }
    >
      {header}
      {children}
    </ScrollView>
  ) : (
    <View style={[styles.content, styles.fill]}>
      {header}
      {children}
    </View>
  );

  return (
    <SafeAreaView edges={['top']} style={styles.safeArea}>
      {keyboardAware ? (
        <KeyboardAvoidingView
          style={styles.fill}
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        >
          {body}
        </KeyboardAvoidingView>
      ) : (
        body
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: colors.bg },
  content: { paddingHorizontal: screenPadding, paddingBottom: space[6], gap: space[4] },
  fill: { flex: 1 },
  title: { paddingTop: space[4] },
  back: {
    width: sizes.touchMin,
    height: sizes.touchMin,
    justifyContent: 'center',
    marginTop: space[2],
  },
});
