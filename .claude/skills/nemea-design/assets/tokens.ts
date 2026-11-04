/**
 * NEMEA · Design tokens v1 (Deep Teal)
 * Copiar a apps/mobile/src/shared/theme/tokens.ts en la Fase 0.
 * Única fuente de verdad visual: no uses hex ni tamaños sueltos fuera de aquí.
 */

export const palette = {
  bg: '#0B1519',
  surface: '#182628',
  surfaceRaised: '#1F3133', // propuesto: sheets, modales, card pulsada
  primary: '#26C6BD',
  primaryPressed: '#1FA9A1', // propuesto
  secondary: '#5A8D96',
  text: '#F3FAFA',
  textMuted: '#8AA3A8',
  onPrimary: '#0B1519',

  // Sistemas de gamificación (funcionales, nunca fondos de pantalla)
  coins: '#F4B740',
  diamonds: '#4FD2F0',
  ranking: '#FF6E86',
  xp: '#A78BFA',

  // Estados (propuestos; validar en pantallas reales)
  success: '#3DD68C',
  warning: '#F4B740',
  danger: '#FF5C6C',
} as const;

const alpha = (hex: string, a: number) =>
  `${hex}${Math.round(a * 255).toString(16).padStart(2, '0')}`;

export const colors = {
  ...palette,
  border: alpha(palette.secondary, 0.35),
  borderStrong: alpha(palette.secondary, 0.6),
  primarySoft: alpha(palette.primary, 0.12), // fila del usuario en ranking, chip activo suave
  overlay: alpha(palette.bg, 0.72),
  photoScrim: [alpha(palette.bg, 0), alpha(palette.bg, 0.85)] as const, // degradado sobre fotos
  skeleton: palette.surface,
} as const;

export const fonts = {
  display: 'Sora_700Bold',
  heading: 'Sora_600SemiBold',
  body: 'Inter_400Regular',
  bodyMedium: 'Inter_500Medium',
  bodySemibold: 'Inter_600SemiBold',
} as const;

export const typography = {
  display: { fontFamily: fonts.display, fontSize: 40, lineHeight: 44, letterSpacing: -0.8 },
  h1: { fontFamily: fonts.display, fontSize: 28, lineHeight: 34, letterSpacing: -0.4 },
  h2: { fontFamily: fonts.heading, fontSize: 22, lineHeight: 28, letterSpacing: -0.2 },
  h3: { fontFamily: fonts.heading, fontSize: 18, lineHeight: 24 },
  body: { fontFamily: fonts.body, fontSize: 15, lineHeight: 22 },
  bodyStrong: { fontFamily: fonts.bodySemibold, fontSize: 15, lineHeight: 22 },
  label: { fontFamily: fonts.bodyMedium, fontSize: 13, lineHeight: 18 },
  caption: { fontFamily: fonts.body, fontSize: 11, lineHeight: 14 },
  stat: { fontFamily: fonts.display, fontSize: 32, lineHeight: 36, fontVariant: ['tabular-nums'] as const },
  counter: { fontFamily: fonts.display, fontSize: 72, lineHeight: 76, fontVariant: ['tabular-nums'] as const },
} as const;

export const space = { 0: 0, 1: 4, 2: 8, 3: 12, 4: 16, 5: 20, 6: 24, 8: 32, 10: 40, 12: 48 } as const;
export const screenPadding = space[5];

export const radius = { sm: 8, md: 14, lg: 16, xl: 20, hero: 24, full: 999 } as const;

export const sizes = {
  touchMin: 44,
  buttonHeight: 52,
  tabBarHeight: 64,
  avatarSm: 32,
  avatarMd: 44,
  avatarLg: 72,
} as const;

export const shadow = {
  card: { shadowColor: '#000', shadowOpacity: 0.25, shadowRadius: 12, shadowOffset: { width: 0, height: 6 }, elevation: 4 },
} as const;

export const motion = {
  fast: 150,
  base: 220,
  slow: 320,
  celebration: 1200, // solo logros, récords, podios, subida de nivel
} as const;

export const theme = { colors, fonts, typography, space, radius, sizes, shadow, motion } as const;
export type Theme = typeof theme;
