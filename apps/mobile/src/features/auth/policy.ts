/**
 * Espejo, SOLO para la experiencia de usuario, de las reglas que aplica la API
 * (`apps/api/app/modules/profiles/policy.py`). La API es la autoridad: si estos valores se
 * desincronizan, la API rechaza con un error claro (p. ej. 409 `terms_outdated` → actualizar).
 */

// Decidido (2026-11-05), pendiente de revisión legal antes de publicar (decisiones-pendientes #15).
export const MIN_AGE_YEARS = 14;
export const MAX_AGE_YEARS = 120;
// Versión de los textos legales que muestra esta versión de la app.
export const CURRENT_TERMS_VERSION = '2026-11-05';

export const PASSWORD_MIN_LENGTH = 10;
export const OTP_LENGTH = 6;
// Espera entre reenvíos de código (evita agotar el límite de correos de Supabase).
export const RESEND_COOLDOWN_SECONDS = 60;

export const USERNAME_PATTERN = /^[a-z0-9_.]{3,20}$/;
export const USERNAME_CHANGE_COOLDOWN_DAYS = 30;

export type CalendarDate = { year: number; month: number; day: number };

/** Años cumplidos (mismo criterio que la API: el 29-F cumple el 1 de marzo). */
export function ageOn(birth: CalendarDate, today: CalendarDate): number {
  const hadBirthday =
    today.month > birth.month || (today.month === birth.month && today.day >= birth.day);
  return today.year - birth.year - (hadBirthday ? 0 : 1);
}

/** Fecha real del calendario (descarta 31/02, 29/02 en años no bisiestos, etc.). */
export function isRealDate({ year, month, day }: CalendarDate): boolean {
  const date = new Date(Date.UTC(year, month - 1, day));
  return (
    date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day
  );
}

export function todayLocal(now: Date = new Date()): CalendarDate {
  return { year: now.getFullYear(), month: now.getMonth() + 1, day: now.getDate() };
}

export function toIsoDate({ year, month, day }: CalendarDate): string {
  const pad = (value: number) => String(value).padStart(2, '0');
  return `${year}-${pad(month)}-${pad(day)}`;
}

/** Mismas reglas de formato de username que la API (sin la lista de reservados). */
export function isValidUsernameFormat(username: string): boolean {
  return (
    USERNAME_PATTERN.test(username) &&
    !username.startsWith('.') &&
    !username.endsWith('.') &&
    !username.includes('..')
  );
}
