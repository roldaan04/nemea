/**
 * Recompensas con dibujo propio (ADR 0010). Hoy vacío: `RewardIcon` usa el icono duotono de
 * Phosphor. Cuando diseño entregue un asset (SVG exportado a PNG @1x/@2x/@3x o PNG con fondo
 * transparente), se copia a `assets/rewards/` y se registra aquí; ninguna pantalla cambia.
 *
 * @example
 * export const REWARD_ASSETS: RewardAssets = {
 *   trophy: require('../../../assets/rewards/trophy.png'),
 * };
 */
export type RewardKind = 'coins' | 'diamond' | 'xp' | 'trophy' | 'medal' | 'crown' | 'achievement';
/** Recurso estático de Metro: el número que devuelve `require('…png')`. */
export type RewardAssets = Partial<Record<RewardKind, number>>;

export const REWARD_ASSETS: RewardAssets = {};
