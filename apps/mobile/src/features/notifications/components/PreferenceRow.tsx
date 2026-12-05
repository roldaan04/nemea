import { StyleSheet, Switch, View } from 'react-native';

import { AppIcon, AppText } from '@/shared/components';
import { colors, space } from '@/shared/theme';

import type { PreferenceOption } from '../preferences';

export type PreferenceRowProps = {
  option: PreferenceOption;
  value: boolean;
  onChange: (value: boolean) => void;
};

/** Una preferencia con interruptor. El estado se anuncia con el rol `switch`, no solo con color. */
export function PreferenceRow({ option, value, onChange }: PreferenceRowProps) {
  return (
    <View style={styles.row}>
      <AppIcon name={option.icon} container={option.tint} />
      <View style={styles.text}>
        <AppText variant="bodyStrong">{option.title}</AppText>
        <AppText variant="label" color="textMuted">
          {option.description}
        </AppText>
      </View>
      <Switch
        value={value}
        onValueChange={onChange}
        accessibilityLabel={option.title}
        accessibilityHint={option.description}
        trackColor={{ false: colors.borderStrong, true: colors.primary }}
        thumbColor={colors.text}
        ios_backgroundColor={colors.borderStrong}
        testID={`preference-${option.key}`}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space[3], paddingVertical: space[3] },
  text: { flex: 1, gap: space[1] },
});
