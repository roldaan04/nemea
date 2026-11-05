import { useRouter } from 'expo-router';
import { StyleSheet } from 'react-native';

import { AppText } from '@/shared/components';

/** Texto de la casilla obligatoria con enlaces a los textos legales (se abren en modal). */
export function LegalConsentLabel() {
  const router = useRouter();
  return (
    <AppText variant="label">
      Acepto los{' '}
      <AppText
        variant="label"
        color="primary"
        accessibilityRole="link"
        onPress={() => router.push('/legal/terms')}
        style={styles.link}
      >
        Términos
      </AppText>{' '}
      y la{' '}
      <AppText
        variant="label"
        color="primary"
        accessibilityRole="link"
        onPress={() => router.push('/legal/privacy')}
        style={styles.link}
      >
        Política de privacidad
      </AppText>
      .
    </AppText>
  );
}

const styles = StyleSheet.create({
  link: { textDecorationLine: 'underline' },
});
