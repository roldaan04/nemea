import type { IconName } from '@/shared/icons/registry';
import type { IconTint } from '@/shared/components/AppIcon';
import { APP_NAME } from '@/shared/brand';
import { formatNumber, NBSP, pluralize } from '@/shared/util/format';

import type { GameRules, PercentBand } from './types';

/** Orden de lectura: primero cómo se compite; XP, niveles y logros, al final (lo secundario). */
export const GUIDE_SECTION_KEYS = [
  'about',
  'league',
  'attempts',
  'ranking',
  'coins',
  'diamonds',
  'premium',
  'social',
  'xp',
  'achievements',
] as const;
export type GuideSectionKey = (typeof GUIDE_SECTION_KEYS)[number];

export type GuideSection = {
  key: GuideSectionKey;
  title: string;
  icon: IconName;
  tint: IconTint;
  paragraphs: string[];
};

export const isGuideSectionKey = (value: unknown): value is GuideSectionKey =>
  typeof value === 'string' && (GUIDE_SECTION_KEYS as readonly string[]).includes(value);

const pts = (value: number) => `${formatNumber(value)}${NBSP}pts`;
const percent = (band: PercentBand) => `top ${formatNumber(band.top_percent)}${NBSP}%`;
const bandList = (bands: PercentBand[], unit: (value: number) => string) =>
  bands.map((band) => `${percent(band)}, ${unit(band.value)}`).join('; ');

/**
 * Textos de la guía con las cifras reales de la API. Función pura: lo que dice la guía es lo que
 * aplica el backend (no hay números escritos a mano aquí). Los logros se pintan aparte, desde
 * `/me/achievements`.
 */
export function guideSections(rules: GameRules): GuideSection[] {
  const { league, scoring, season, coins, diamonds, xp } = rules;
  const slots = pluralize(league.slots_per_week, 'reto', 'retos');
  const xpUnit = (value: number) => `${formatNumber(value)}${NBSP}XP`;
  const zone = league.timezone === 'Europe/Madrid' ? 'hora de España' : league.timezone;
  const levels = xp.level_thresholds
    .slice(1, 5)
    .map((value, index) => `nivel ${index + 2}: ${xpUnit(value)}`)
    .join(' · ');

  return [
    {
      key: 'about',
      title: `Qué es ${APP_NAME}`,
      icon: 'challenges',
      tint: 'primary',
      paragraphs: [
        'Retos físicos y de habilidad que se miden: triples seguidos, toques de balón, flexiones en un minuto… Eliges uno, lo grabas y compites con tu mejor marca.',
        'Cada reto se juega en modo Liga (puntúa para el ranking) o Libre (para entrenar, sumar XP y diamantes). Lo eliges antes de empezar.',
      ],
    },
    {
      key: 'league',
      title: 'Liga y huecos',
      icon: 'trophy',
      tint: 'ranking',
      paragraphs: [
        `Cada semana tienes ${slots} de Liga. Todo el mundo tiene los mismos: no se compran ni se regalan.`,
        `La semana empieza el ${league.week_starts} (${zone}). Los huecos que no uses no se acumulan.`,
        'Elegir un reto como Liga gasta un hueco y no se puede deshacer en cuanto empiezas el primer intento.',
      ],
    },
    {
      key: 'attempts',
      title: 'Intentos y validación',
      icon: 'video',
      tint: 'neutral',
      paragraphs: [
        'Cada reto tiene un número fijo de intentos, igual para todos. Un intento cuenta desde que pulsas «Grabar».',
        'Grabas el intento con la cámara de la app y un revisor lo valida viendo el vídeo. Solo cuentan los intentos validados; si se rechaza, verás el motivo.',
        'Tu resultado en un reto es tu mejor intento validado. Graba siguiendo las indicaciones de validación de cada reto.',
      ],
    },
    {
      key: 'ranking',
      title: 'Puntos, ranking y temporadas',
      icon: 'ranking',
      tint: 'ranking',
      paragraphs: [
        `En cada reto de Liga compites contra quienes lo juegan la misma semana. El podio da ${pts(scoring.podium[0] ?? 0)}, ${pts(scoring.podium[1] ?? 0)} y ${pts(scoring.podium[2] ?? 0)}; después, según tu puesto: ${bandList(scoring.bands, pts)}. Todo resultado validado suma al menos ${pts(scoring.minimum)}.`,
        'Los empates comparten puesto y puntos. Los puntos se recalculan con cada validación hasta que se congela la temporada.',
        `Una temporada es un mes natural. ${season.validation_grace_days === 1 ? 'El primer día' : `Los primeros ${formatNumber(season.validation_grace_days)} días`} del mes siguiente aún se validan los intentos pendientes; después, la clasificación queda congelada y se reparte la XP de fin de temporada.`,
        'Solo los retos de Liga dan puntos. Ni las monedas, ni los diamantes, ni la XP, ni Premium cambian tu puesto.',
      ],
    },
    {
      key: 'coins',
      title: 'Monedas',
      icon: 'coins',
      tint: 'coins',
      paragraphs: [
        `Empiezas con ${formatNumber(coins.welcome)} monedas. Cada semana de Liga recibes ${formatNumber(coins.weekly)}, suficientes para tus retos de Liga, y ${formatNumber(coins.weekly_activity)} más si validas algún intento esa semana.`,
        'Sirven para entrar en retos de Liga y Libres y, más adelante, para personalizar tu perfil.',
        'Las monedas nunca compran puntos, intentos, huecos de Liga ni diamantes.',
      ],
    },
    {
      key: 'diamonds',
      title: 'Diamantes',
      icon: 'diamond',
      tint: 'diamonds',
      paragraphs: [
        'Los diamantes miden tu mérito: se ganan rindiendo en retos validados y no se pueden comprar de ninguna forma.',
        `Cada reto da un mínimo a quien lo completa y bastante más a los mejores: ${diamonds.formula}. En Liga se reparten ${pluralize(league.settlement_delay_hours, 'hora', 'horas')} después de cerrar la semana.`,
        `En retos Libres puedes ganar hasta ${formatNumber(diamonds.free_weekly_cap)} diamantes por semana.`,
        diamonds.shop_available
          ? 'Puedes canjearlos en la tienda.'
          : 'La tienda de diamantes llegará pronto. Mientras, ve sumando.',
      ],
    },
    {
      key: 'premium',
      title: 'Gratis y Premium',
      icon: 'sparkle',
      tint: 'primary',
      paragraphs: [
        'Con la versión gratuita compites exactamente igual: mismos huecos, mismos intentos, mismos puntos.',
        'Premium (próximamente) quitará anuncios y dará extras de personalización y retos Libres. Pagar nunca te sube en el ranking.',
      ],
    },
    {
      key: 'social',
      title: 'Amigos y grupos',
      icon: 'group',
      tint: 'primary',
      paragraphs: [
        'Añade amigos para ver su ranking y lo que juegan esta semana. Crea o únete a grupos privados con su propia clasificación, con los mismos puntos de Liga.',
        'Te avisamos cuando te superan, cuando validan tus intentos y cuando te quedan retos de Liga por jugar. Puedes elegir qué avisos recibir en «Avisos».',
      ],
    },
    {
      key: 'xp',
      title: 'XP y niveles',
      icon: 'xp',
      tint: 'xp',
      paragraphs: [
        `Cada reto con un intento validado te da ${xpUnit(xp.base)}, en Liga o Libre. En Liga, además, por puesto: ${xp.league_podium.map(xpUnit).join(', ')} al podio y ${bandList(xp.league_bands, xpUnit)}.`,
        `Al cerrar la temporada: ${xpUnit(season.end_xp_first)} al campeón, ${xpUnit(season.end_xp_podium)} al podio, ${bandList(season.end_xp_bands, xpUnit)} y ${xpUnit(season.end_xp_rest)} al resto.`,
        `Tu nivel nunca baja ni se reinicia: ${levels}…`,
      ],
    },
    {
      key: 'achievements',
      title: 'Logros',
      icon: 'achievement',
      tint: 'xp',
      paragraphs: ['Se ganan una sola vez y no se pierden. Cada uno da XP.'],
    },
  ];
}
