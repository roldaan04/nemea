import { useRouter } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, Screen } from '@/shared/components';
import { space } from '@/shared/theme';

import type { LegalDocument } from './content';

/** Pantalla de un texto legal (modal). */
export function LegalScreen({ document }: { document: LegalDocument }) {
  const router = useRouter();
  return (
    <Screen title={document.title}>
      <AppText variant="caption" color="textMuted">
        Versión {document.version} · Texto provisional pendiente de revisión legal
      </AppText>
      {document.sections.map((section) => (
        <View key={section.heading} style={styles.section}>
          <AppText variant="h3" accessibilityRole="header">
            {section.heading}
          </AppText>
          <AppText color="textMuted">{section.body}</AppText>
        </View>
      ))}
      <Button label="Cerrar" variant="secondary" onPress={() => router.back()} fullWidth />
    </Screen>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[2] },
});
