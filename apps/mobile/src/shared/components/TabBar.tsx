import type { BottomTabBarProps } from 'expo-router/js-tabs';
import { Pressable, StyleSheet, View } from 'react-native';

import { borderWidth, colors, iconSize, radius, sizes, space } from '@/shared/theme';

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
        const badge = badgeText(options.tabBarBadge);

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
            accessibilityLabel={badge ? `${label}, ${badge} sin leer` : label}
            onPress={onPress}
            onLongPress={onLongPress}
            style={styles.item}
          >
            <View>
              {options.tabBarIcon?.({ focused, color, size: iconSize.lg })}
              {badge ? (
                <View style={styles.badge}>
                  <AppText variant="caption" color="onPrimary" maxFontSizeMultiplier={1.3}>
                    {badge}
                  </AppText>
                </View>
              ) : null}
            </View>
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

const MAX_BADGE = 9;

/** Distintivo numérico (avisos sin leer): «1»…«9», «9+». */
function badgeText(value: unknown): string | null {
  if (typeof value === 'number') {
    if (value <= 0) return null;
    return value > MAX_BADGE ? `${MAX_BADGE}+` : String(value);
  }
  return typeof value === 'string' && value ? value : null;
}

const styles = StyleSheet.create({
  badge: {
    position: 'absolute',
    top: -space[1],
    right: -space[3],
    minWidth: space[5],
    paddingHorizontal: space[1],
    borderRadius: radius.full,
    backgroundColor: colors.primary,
    alignItems: 'center',
  },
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
