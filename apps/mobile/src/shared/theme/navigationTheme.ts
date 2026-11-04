import { DarkTheme, type Theme } from 'expo-router';

import { colors } from './tokens';

/**
 * Tema de navegación derivado de los tokens: evita fondos blancos de los contenedores de
 * React Navigation durante transiciones (v1 solo oscuro).
 */
export const navigationTheme: Theme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    background: colors.bg,
    card: colors.surface,
    primary: colors.primary,
    text: colors.text,
    border: colors.border,
    notification: colors.ranking,
  },
};
