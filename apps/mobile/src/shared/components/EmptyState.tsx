import type { LucideIcon } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { colors, iconSize, space } from '@/shared/theme';

import { AppText } from './AppText';
import { Button } from './Button';

export type EmptyStateProps = {
  icon: LucideIcon;
  title: string;
  message: string;
  action?: { label: string; onPress: () => void };
};

/** Estado vacío: icono outline grande, título, explicación y CTA opcional (nemea-design §10). */
export function EmptyState({ icon: Icon, title, message, action }: EmptyStateProps) {
  return (
    <View style={styles.container}>
      <Icon size={iconSize.xl} color={colors.secondary} accessibilityElementsHidden />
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
