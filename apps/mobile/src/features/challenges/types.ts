import type { PhotoSource } from '@/shared/components/Photo';

/**
 * Modalidad que muestra el chip del reto en listados.
 * TODO(decision-pendiente #22): confirmar si indica que el reto es elegible para Liga o si es la
 * modalidad sugerida; el usuario siempre elige Liga o Libre antes del primer intento (R1).
 */
export type ChallengeMode = 'league' | 'free';

/** Resumen de reto tal como lo mostrarán los listados (forma prevista del contrato de la API). */
export type ChallengeSummary = {
  id: string;
  title: string;
  description: string;
  mode: ChallengeMode;
  /** Intentos por participación; definidos por el reto e iguales para todos (R6). */
  maxAttempts: number;
  /** Coste de entrada en monedas. */
  costCoins: number;
  /** Rango de diamantes por rendimiento (R15). */
  rewardDiamonds: { min: number; max: number };
  /** En la Fase 0 es un asset local; con la API será una URL firmada de Storage. */
  image: PhotoSource;
};
