import type { AuthFailureCode } from './authService';
import { PASSWORD_MIN_LENGTH } from './policy';

/**
 * Mensajes para el usuario por cada fallo de autenticación. Genéricos a propósito: no revelan
 * si un email está registrado.
 */
export const AUTH_FAILURE_MESSAGES: Record<AuthFailureCode, string> = {
  invalid_credentials: 'Email o contraseña incorrectos.',
  email_not_confirmed: 'Confirma tu email para entrar. Te enviamos un código.',
  weak_password: `Contraseña demasiado débil: usa al menos ${PASSWORD_MIN_LENGTH} caracteres con letras y números.`,
  same_password: 'La nueva contraseña tiene que ser distinta de la anterior.',
  invalid_code: 'El código no es válido o ha caducado. Pide uno nuevo.',
  rate_limited: 'Demasiados intentos. Espera un momento y vuelve a probar.',
  network: 'No hay conexión. Revisa tu red e inténtalo de nuevo.',
  unknown: 'Algo ha fallado. Inténtalo de nuevo en unos minutos.',
};

export function authFailureMessage(error: unknown): string {
  const code = (error as { code?: AuthFailureCode } | null)?.code;
  return (code && AUTH_FAILURE_MESSAGES[code]) ?? AUTH_FAILURE_MESSAGES.unknown;
}
