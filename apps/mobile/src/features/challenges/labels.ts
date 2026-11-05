/**
 * Etiquetas en español de valores del catálogo que la API envía como código.
 *
 * Son tolerantes a propósito: la API puede añadir disciplinas o dificultades nuevas y una app ya
 * instalada debe mostrarlas con una etiqueta genérica en lugar de romperse o enseñar el código.
 */
const DISCIPLINES: Readonly<Record<string, string>> = {
  basketball: 'Baloncesto',
  football: 'Fútbol',
  athletics: 'Atletismo',
  strength: 'Fuerza',
};

const DIFFICULTIES: Readonly<Record<string, string>> = {
  easy: 'Fácil',
  medium: 'Media',
  hard: 'Difícil',
};

// `Object.hasOwn` evita que códigos como «constructor» devuelvan propiedades heredadas.
const lookup = (table: Readonly<Record<string, string>>, code: string, fallback: string) =>
  Object.hasOwn(table, code) ? (table[code] ?? fallback) : fallback;

export const disciplineLabel = (code: string): string => lookup(DISCIPLINES, code, 'Otros');

export const difficultyLabel = (code: string): string =>
  lookup(DIFFICULTIES, code, 'Sin clasificar');

/** Duración legible: «60 segundos», «2 minutos», «1 min 30 s». */
export function durationLabel(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  if (minutes === 0) return `${seconds} ${seconds === 1 ? 'segundo' : 'segundos'}`;
  if (seconds === 0) return `${minutes} ${minutes === 1 ? 'minuto' : 'minutos'}`;
  return `${minutes} min ${seconds} s`;
}
