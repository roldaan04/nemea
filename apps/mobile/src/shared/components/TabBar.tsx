import type { BottomTabBarProps } from 'expo-router/js-tabs';
import { Pressable, StyleSheet, View } from 'react-native';

import { borderWidth, colors, iconSize, sizes, space } from '@/shared/theme';

import { AppText } from './AppText';

/**
 * Barra inferior de NEMEA para `expo-router/js-tabs`: icono + etiqueta siempre (nunca solo
 * color), estado seleccionado anunciado y altura con la zona segura inferior.
 * El icono de cada tab se declara con `tabBarIcon` en las opciones de la pantalla.
 */
export function TabBar({ state, descriptors, emitter, navigateToTab, insets }: BottomTabBarProps) {
  return (
    <View
      accessibilityRole="tablist"
      accessibilityLabel="Navegación principal"
      style={[
        styles.bar,
        { height: sizes.tabBarHeight + insets.bottom, paddingBottom: insets.bottom },
      ]}
    >
      {state.routes.map((route, index) => {
        const descriptor = descriptors[route.key];
        if (!descriptor) return null;
        const { options } = descriptor;
        const focused = index === state.index;
        const label = options.title ?? route.name;
        const color = focused ? colors.primary : colors.textMuted;

        const onPress = () => {
          const event = emitter.emit({
            type: 'tabPress',
            target: route.key,
            canPreventDefault: true,
          });
          if (!focused && !event.defaultPrevented) navigateToTab(route.key);
        };
        const onLongPress = () => emitter.emit({ type: 'tabLongPress', target: route.key });

        return (
          <Pressable
            key={route.key}
            accessibilityRole="tab"
            accessibilityState={{ selected: focused }}
            accessibilityLabel={label}
            onPress={onPress}
            onLongPress={onLongPress}
            style={styles.item}
          >
            {options.tabBarIcon?.({ focused, color, size: iconSize.lg })}
            <AppText
              variant="caption"
              color={focused ? 'primary' : 'textMuted'}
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
  bar: {
    flexDirection: 'row',
    backgroundColor: colors.surface,
    borderTopWidth: borderWidth.hairline,
    borderTopColor: colors.border,
  },
  item: {
    flex: 1,
    minHeight: sizes.touchMin,
    alignItems: 'center',
    justifyContent: 'center',
    gap: space[1],
  },
});
