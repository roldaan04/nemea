import { isAuthError, type EmailOtpType } from '@supabase/supabase-js';
import * as Linking from 'expo-linking';

import { getSupabase } from './supabase';

/**
 * Operaciones de autenticación sobre Supabase Auth.
 *
 * Los errores se traducen a códigos propios (`AuthFailure`) para que la UI muestre mensajes en
 * español y genéricos: nunca se revela si un email está registrado (registro y recuperación
 * responden igual exista o no la cuenta).
 */
export type AuthFailureCode =
  | 'invalid_credentials'
  | 'email_not_confirmed'
  | 'weak_password'
  | 'same_password'
  | 'invalid_code'
  | 'rate_limited'
  | 'network'
  | 'unknown';

export class AuthFailure extends Error {
  readonly code: AuthFailureCode;

  constructor(code: AuthFailureCode) {
    super(code);
    this.name = 'AuthFailure';
    this.code = code;
  }
}

const CODE_MAP: Record<string, AuthFailureCode> = {
  invalid_credentials: 'invalid_credentials',
  email_not_confirmed: 'email_not_confirmed',
  weak_password: 'weak_password',
  same_password: 'same_password',
  otp_expired: 'invalid_code',
  over_email_send_rate_limit: 'rate_limited',
  over_request_rate_limit: 'rate_limited',
};

export function toAuthFailure(error: unknown): AuthFailure {
  if (isAuthError(error)) {
    if (error.name === 'AuthRetryableFetchError' || error.status === 0) {
      return new AuthFailure('network');
    }
    return new AuthFailure(CODE_MAP[error.code ?? ''] ?? 'unknown');
  }
  return new AuthFailure('network');
}

async function run(operation: () => Promise<{ error: unknown }>): Promise<void> {
  let error: unknown;
  try {
    ({ error } = await operation());
  } catch (thrown) {
    throw toAuthFailure(thrown);
  }
  if (error) throw toAuthFailure(error);
}

/** URL de respaldo de los correos (el código de 6 dígitos es la vía principal). */
export const authCallbackUrl = () => Linking.createURL('auth/callback');

/** Registro. Si el email ya existe, Supabase responde igual (sin revelar nada). */
export function signUp(email: string, password: string): Promise<void> {
  return run(() =>
    getSupabase().auth.signUp({
      email,
      password,
      options: { emailRedirectTo: authCallbackUrl() },
    }),
  );
}

/** Confirma el email con el código de 6 dígitos. Al acertar, queda la sesión iniciada. */
export function verifySignupCode(email: string, code: string): Promise<void> {
  return run(() => getSupabase().auth.verifyOtp({ email, token: code, type: 'signup' }));
}

export function resendSignupCode(email: string): Promise<void> {
  return run(() =>
    getSupabase().auth.resend({
      type: 'signup',
      email,
      options: { emailRedirectTo: authCallbackUrl() },
    }),
  );
}

export function signIn(email: string, password: string): Promise<void> {
  return run(() => getSupabase().auth.signInWithPassword({ email, password }));
}

/**
 * Pide el código de recuperación. Solo propaga errores de red o de límite: cualquier otro
 * resultado se trata como éxito para no revelar si el email existe.
 */
export async function requestPasswordReset(email: string): Promise<void> {
  try {
    await run(() =>
      getSupabase().auth.resetPasswordForEmail(email, { redirectTo: authCallbackUrl() }),
    );
  } catch (error) {
    if (
      error instanceof AuthFailure &&
      (error.code === 'network' || error.code === 'rate_limited')
    ) {
      throw error;
    }
  }
}

/** Valida el código de recuperación: abre una sesión temporal para cambiar la contraseña. */
export function verifyRecoveryCode(email: string, code: string): Promise<void> {
  return run(() => getSupabase().auth.verifyOtp({ email, token: code, type: 'recovery' }));
}

export function updatePassword(password: string): Promise<void> {
  return run(() => getSupabase().auth.updateUser({ password }));
}

/** Cierra la sesión en este dispositivo. */
type SignOutHook = () => Promise<void>;
const beforeSignOutHooks = new Set<SignOutHook>();

/**
 * Registra trabajo que necesita la sesión justo antes de cerrarla (p. ej. dar de baja el
 * dispositivo para push, Fase 7). Es de mejor esfuerzo: si falla, se cierra sesión igualmente.
 * Devuelve la función para quitar el registro.
 */
export function onBeforeSignOut(hook: SignOutHook): () => void {
  beforeSignOutHooks.add(hook);
  return () => beforeSignOutHooks.delete(hook);
}

export async function signOut(): Promise<void> {
  // Un fallo aquí (sin red) no debe impedir cerrar sesión: el token caducará en el servidor.
  await Promise.allSettled([...beforeSignOutHooks].map((hook) => hook()));
  return run(() => getSupabase().auth.signOut({ scope: 'local' }));
}

const CALLBACK_TYPES: readonly EmailOtpType[] = ['signup', 'email', 'recovery'];

/** Procesa el enlace de respaldo `…/auth/callback?token_hash=…&type=…`. */
export async function handleAuthCallback(url: string): Promise<EmailOtpType> {
  const { queryParams } = Linking.parse(url);
  const tokenHash = queryParams?.token_hash;
  const type = queryParams?.type;
  if (typeof tokenHash !== 'string' || !CALLBACK_TYPES.includes(type as EmailOtpType)) {
    throw new AuthFailure('invalid_code');
  }
  const otpType = type as EmailOtpType;
  await run(() => getSupabase().auth.verifyOtp({ token_hash: tokenHash, type: otpType }));
  return otpType;
}
