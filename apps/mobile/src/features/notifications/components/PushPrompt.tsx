import { BellRing } from 'lucide-react-native';
import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, Card } from '@/shared/components';
import { colors, iconSize, space } from '@/shared/theme';

import { enablePush, pushAvailability, pushPermission, type PushPermission } from '../push';

/**
 * Invita a activar los avisos push. Solo aparece si el dispositivo puede recibirlos y el permiso
 * aún no se ha concedido. En Expo Go no se muestra: allí basta con el feed.
 */
export function PushPrompt() {
  const [permission, setPermission] = useState<PushPermission | null>(null);
  const [busy, setBusy] = useState(false);
  const available = pushAvailability() === 'available';

  useEffect(() => {
    if (!available) return;
    void pushPermission()
      .then(setPermission)
      .catch(() => setPermission('denied'));
  }, [available]);

  if (!available || permission === null || permission === 'granted') return null;

  const enable = () => {
    setBusy(true);
    enablePush()
      .then((ok) => setPermission(ok ? 'granted' : 'denied'))
      .catch(() => setPermission('denied'))
      .finally(() => setBusy(false));
  };

  return (
    <Card>
      <View style={styles.row}>
        <BellRing size={iconSize.lg} color={colors.primary} />
        <View style={styles.text}>
          <AppText variant="bodyStrong">Que no te pillen dormido</AppText>
          <AppText color="textMuted">
            {permission === 'denied'
              ? 'Tienes los avisos desactivados. Puedes activarlos en los ajustes del móvil.'
              : 'Te avisamos cuando te adelanten o batan tu récord. Nada más.'}
          </AppText>
        </View>
      </View>
      {permission === 'undetermined' ? (
        <Button label="Activar avisos" onPress={enable} loading={busy} fullWidth />
      ) : null}
    </Card>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: space[3], marginBottom: space[3] },
  text: { flex: 1, gap: space[1] },
});
