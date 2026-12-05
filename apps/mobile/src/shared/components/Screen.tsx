import { AppIcon } from './AppIcon';
import type { ComponentRef, ReactNode, Ref } from 'react';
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

import { colors, screenPadding, sizes, space } from '@/shared/theme';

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
  /** Acceso al ScrollView (solo con `scroll`), p. ej. para abrir la pantalla en una sección. */
  scrollRef?: Ref<ComponentRef<typeof ScrollView>>;
};

/** Contenedor de pantalla: zona segura superior, fondo `bg` y margen lateral de tokens. */
export function Screen({
  children,
  title,
  scroll = true,
  keyboardAware = false,
  refresh,
  onBack,
  scrollRef,
}: ScreenProps) {
  const back = onBack ? (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Volver"
      onPress={onBack}
      hitSlop={space[2]}
      style={styles.back}
    >
      <AppIcon name="back" size="lg" color="text" />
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
      ref={scrollRef}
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
