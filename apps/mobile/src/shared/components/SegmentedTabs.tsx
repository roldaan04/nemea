import { Pressable, StyleSheet, View } from 'react-native';

import { borderWidth, colors, radius, sizes, space } from '@/shared/theme';

import { AppText } from './AppText';

export type SegmentOption<K extends string> = { key: K; label: string };

export type SegmentedTabsProps<K extends string> = {
  options: readonly SegmentOption<K>[];
  selectedKey: K;
  onChange: (key: K) => void;
  /** Nombre del grupo para lectores de pantalla (p. ej. "Filtro de retos"). */
  accessibilityLabel: string;
};

// La pill visual mide `segmentHeight`; el hitSlop completa el área táctil mínima de 44.
const HIT_SLOP = (sizes.touchMin - sizes.segmentHeight) / 2;

/** Pestañas tipo pill (Todos/Liga/Libres/Mis retos; Mensual/Histórico/Amigos). */
export function SegmentedTabs<K extends string>({
  options,
  selectedKey,
  onChange,
  accessibilityLabel,
}: SegmentedTabsProps<K>) {
  return (
    <View style={styles.row} accessibilityRole="tablist" accessibilityLabel={accessibilityLabel}>
      {options.map(({ key, label }) => {
        const selected = key === selectedKey;
        return (
          <Pressable
            key={key}
            accessibilityRole="tab"
            accessibilityState={{ selected }}
            accessibilityLabel={label}
            hitSlop={HIT_SLOP}
            onPress={() => {
              if (!selected) onChange(key);
            }}
            style={[styles.pill, selected ? styles.selected : styles.unselected]}
          >
            <AppText
              variant="label"
              color={selected ? 'onPrimary' : 'textMuted'}
              maxFontSizeMultiplier={1.3}
              numberOfLines={1}
            >
              {label}
            </AppText>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: space[2] },
  pill: {
    flex: 1,
    minHeight: sizes.segmentHeight,
    paddingHorizontal: space[3],
    borderRadius: radius.full,
    alignItems: 'center',
    justifyContent: 'center',
  },
  selected: { backgroundColor: colors.primary },
  unselected: {
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
});
