import { appLink } from '@/features/social/links';

/*
 * Texto de un resultado compartido (R29): logro + reto + enlace al reto para que el otro lo
 * intente. Sin datos personales más allá del nombre de usuario público.
 */
export type SharedResult = {
  username: string;
  challengeId: string;
  challengeTitle: string;
  /** Resultado ya formateado («217 toques», «12,48 s»). */
  result: string;
};

export function resultShareMessage({
  username,
  challengeId,
  challengeTitle,
  result,
}: SharedResult) {
  return (
    `@${username} ha conseguido ${result} en «${challengeTitle}». ¿Te atreves a superarlo? ` +
    appLink(`/challenges/${challengeId}`)
  );
}
