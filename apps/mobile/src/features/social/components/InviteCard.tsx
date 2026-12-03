import { Copy, RefreshCw, Share2 } from 'lucide-react-native';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, Card } from '@/shared/components';
import { space } from '@/shared/theme';

import { formatCode } from '../links';

export type InviteCardProps = {
  title: string;
  message: string;
  code: string;
  onShare: () => void;
  onCopy: () => Promise<void>;
  /** Solo quien puede regenerar el código (tu invitación o el dueño del grupo). */
  onRotate?: () => void;
  rotating?: boolean;
};

/** Código de invitación grande y legible, con compartir, copiar y (opcional) regenerar. */
export function InviteCard({
  title,
  message,
  code,
  onShare,
  onCopy,
  onRotate,
  rotating = false,
}: InviteCardProps) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    void onCopy().then(() => setCopied(true));
  };
  return (
    <Card>
      <View style={styles.body}>
        <AppText variant="h3">{title}</AppText>
        <AppText color="textMuted">{message}</AppText>
        <AppText
          variant="h1"
          tabular
          selectable
          accessibilityLabel={`Código ${code.split('').join(' ')}`}
          style={styles.code}
        >
          {formatCode(code)}
        </AppText>
        <Button label="Compartir invitación" icon={Share2} onPress={onShare} fullWidth />
        <View style={styles.row}>
          <Button
            label={copied ? 'Copiado' : 'Copiar código'}
            icon={Copy}
            variant="ghost"
            onPress={copy}
          />
          {onRotate ? (
            <Button
              label="Nuevo código"
              icon={RefreshCw}
              variant="ghost"
              onPress={onRotate}
              loading={rotating}
              accessibilityHint="El código anterior dejará de funcionar"
            />
          ) : null}
        </View>
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  body: { gap: space[3] },
  code: { textAlign: 'center', letterSpacing: space[1] },
  row: { flexDirection: 'row', justifyContent: 'space-between', flexWrap: 'wrap' },
});
