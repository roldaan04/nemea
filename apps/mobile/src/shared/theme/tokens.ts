/**
 * NEMEA · Design tokens v1.1 (Deep Teal)
 * Única fuente de verdad visual: no uses hex ni tamaños sueltos fuera de aquí.
 *
 * Este archivo existe en dos sitios que deben ser IDÉNTICOS (lo comprueba un test):
 *   - apps/mobile/src/shared/theme/tokens.ts  (el que usa la app)
 *   - .claude/skills/nemea-design/assets/tokens.ts  (referencia de la skill)
 * Sin imports de React Native: app.config.ts también lo importa en Node.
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
  `${hex}${Math.round(a * 255)
    .toString(16)
    .padStart(2, '0')}`;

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
  overline: {
    fontFamily: fonts.bodySemibold,
    fontSize: 11,
    lineHeight: 14,
    letterSpacing: 1.4,
    textTransform: 'uppercase' as const,
  }, // "RETO DESTACADO": etiquetas cortas, nunca texto corrido
  stat: {
    fontFamily: fonts.display,
    fontSize: 32,
    lineHeight: 36,
    fontVariant: ['tabular-nums'] as const,
  },
  counter: {
    fontFamily: fonts.display,
    fontSize: 72,
    lineHeight: 76,
    fontVariant: ['tabular-nums'] as const,
  },
} as const;

export const space = {
  0: 0,
  1: 4,
  2: 8,
  3: 12,
  4: 16,
  5: 20,
  6: 24,
  8: 32,
  10: 40,
  12: 48,
} as const;
export const screenPadding = space[5];

export const borderWidth = { hairline: 1, strong: 1.5 } as const;

export const radius = { sm: 8, md: 14, lg: 16, xl: 20, hero: 24, full: 999 } as const;

export const sizes = {
  touchMin: 44,
  buttonHeight: 52,
  inputHeight: 52,
  tabBarHeight: 64,
  segmentHeight: 36, // pills de SegmentedTabs (área táctil completada con hitSlop)
  chipHeight: 28, // < touchMin: los chips son informativos; si alguno es pulsable, usar hitSlop
  avatarSm: 32,
  avatarMd: 44,
  avatarLg: 72,
  heroHeight: 220, // ChallengeHero en Inicio
  detailHeroHeight: 300, // foto a sangre del detalle de reto
  ctaRound: 48, // botón circular de flecha del hero
  cardThumb: 96, // foto de ChallengeCard
  slotCardHeight: 148, // LeagueSlotCard
  leaderCardWidth: 200, // tarjeta de «Líderes de la semana» (Ranking)
  dot: 6, // paginador de carrusel
  dotActive: 18,
} as const;

export const iconSize = { sm: 14, md: 20, lg: 24, xl: 48 } as const;

/**
 * Iconografía (ADR 0010, Phosphor). Tres categorías con peso propio:
 * - `functional` (navegación y acciones): trazo regular, color de texto.
 * - `status` (validado, error, sin conexión): relleno.
 * - `reward` (monedas, diamantes, XP, trofeos): duotono dentro de un contenedor tintado.
 */
export const iconWeight = { functional: 'regular', status: 'fill', reward: 'duotone' } as const;
export const iconDuotoneOpacity = 0.32;
/** Lado del contenedor circular (o redondeado) de un icono, por tamaño de icono. */
export const iconContainer = { sm: 24, md: 36, lg: 44, xl: 88 } as const;

/** Fondo y borde de un contenedor de icono teñido con el color de su sistema. */
const tint = (hex: string) => ({ background: alpha(hex, 0.14), border: alpha(hex, 0.32) });
export const iconTints = {
  primary: tint(palette.primary),
  coins: tint(palette.coins),
  diamonds: tint(palette.diamonds),
  ranking: tint(palette.ranking),
  xp: tint(palette.xp),
  success: tint(palette.success),
  warning: tint(palette.warning),
  danger: tint(palette.danger),
  neutral: { background: palette.surfaceRaised, border: alpha(palette.secondary, 0.35) },
} as const;

export const shadow = {
  card: {
    shadowColor: '#000',
    shadowOpacity: 0.25,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 6 },
    elevation: 4,
  },
} as const;

export const motion = {
  fast: 150,
  base: 220,
  slow: 320,
  celebration: 1200, // solo logros, récords, podios, subida de nivel
  pulse: 900, // medio ciclo del pulso de Skeleton
  splash: 1200, // splash animado de marca (isotipo → wordmark → slogan)
} as const;

/** Respuesta visual a la interacción (nemea-design §4: pressed escala 0.98 + opacidad). */
export const interaction = {
  pressedScale: 0.98,
  pressedOpacity: 0.85,
  disabledOpacity: 0.4,
  skeletonMinOpacity: 0.45,
} as const;

export const theme = {
  colors,
  fonts,
  typography,
  space,
  borderWidth,
  radius,
  sizes,
  iconSize,
  iconWeight,
  iconContainer,
  iconTints,
  shadow,
  motion,
  interaction,
} as const;
export type Theme = typeof theme;
