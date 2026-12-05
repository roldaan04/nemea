import { StyleSheet, View } from 'react-native';

import type { IconName } from '@/shared/icons/registry';
import { space } from '@/shared/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';
import { Button } from './Button';

export type EmptyStateProps = {
  icon: IconName;
  title: string;
  message: string;
  action?: { label: string; onPress: () => void };
};

/** Estado vacío: icono en un círculo neutro, título, explicación y CTA opcional (nemea-design §10). */
export function EmptyState({ icon, title, message, action }: EmptyStateProps) {
  return (
    <View style={styles.container}>
      <AppIcon name={icon} size="xl" color="secondary" container="neutral" />
      <AppText variant="h3" accessibilityRole="header" style={styles.centered}>
        {title}
      </AppText>
      <AppText color="textMuted" style={styles.centered}>
        {message}
      </AppText>
      {action ? <Button label={action.label} onPress={action.onPress} /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    gap: space[3],
    paddingVertical: space[8],
    paddingHorizontal: space[4],
  },
  centered: { textAlign: 'center' },
});
