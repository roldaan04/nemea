import type { components } from '@/shared/api/schema';

/**
 * Tipos del monedero y la progresión, generados del OpenAPI. `asset`, `reason` y `kind` son
 * `string`: la API puede añadir valores sin romper apps instaladas.
 */
export type Wallet = components['schemas']['WalletResponse'];
export type Movement = components['schemas']['Movement'];
export type MovementPage = components['schemas']['MovementPage'];
export type Achievement = components['schemas']['AchievementResponse'];
export type PersonalRecord = components['schemas']['RecordResponse'];
export type Celebration = components['schemas']['CelebrationResponse'];
