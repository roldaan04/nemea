import { createClient, type SupabaseClient } from '@supabase/supabase-js';

import { config } from '@/config/env';

/**
 * Lo que el panel necesita de Supabase Auth, detrás de una interfaz para poder probarlo sin red.
 *
 * Seguridad (ADR 0012):
 * - La sesión vive en `sessionStorage`: se pierde al cerrar la pestaña y no se comparte entre
 *   pestañas ni sobrevive a reinicios del navegador.
 * - Flujo PKCE y sin leer tokens de la URL (`detectSessionInUrl: false`).
 * - Cerrar sesión es local (`scope: 'local'`): no expulsa al revisor de la app móvil.
 */

export type Assurance = 'none' | 'aal1-enroll' | 'aal1-verify' | 'aal2';
export type TotpEnrollment = { factorId: string; qrCode: string; secret: string };

export interface AuthGateway {
  signIn(email: string, password: string): Promise<void>;
  signOut(): Promise<void>;
  /** Token de acceso actual (Supabase lo renueva solo); nulo sin sesión. */
  accessToken(): Promise<string | null>;
  /** Qué falta para operar: nada, iniciar sesión, dar de alta el 2FA o verificarlo. */
  assurance(): Promise<Assurance>;
  enrollTotp(): Promise<TotpEnrollment>;
  /** Verifica un código TOTP del factor indicado (o del único verificado si se omite). */
  verifyTotp(code: string, factorId?: string): Promise<void>;
  onChange(listener: () => void): () => void;
}

export class AuthError extends Error {
  override name = 'AuthError';
}

const TOTP_CODE = /^\d{6}$/;

export function supabaseGateway(client: SupabaseClient = defaultClient()): AuthGateway {
  return {
    async signIn(email, password) {
      const { error } = await client.auth.signInWithPassword({ email, password });
      // Mensaje genérico: no revela si el email existe.
      if (error) throw new AuthError('Email o contraseña incorrectos.');
    },
    async signOut() {
      await client.auth.signOut({ scope: 'local' });
    },
    async accessToken() {
      const { data } = await client.auth.getSession();
      return data.session?.access_token ?? null;
    },
    async assurance() {
      const { data: session } = await client.auth.getSession();
      if (!session.session) return 'none';
      const { data, error } = await client.auth.mfa.getAuthenticatorAssuranceLevel();
      if (error || !data) return 'none';
      if (data.currentLevel === 'aal2') return 'aal2';
      return data.nextLevel === 'aal2' ? 'aal1-verify' : 'aal1-enroll';
    },
    async enrollTotp() {
      // Altas a medias de intentos anteriores: se limpian para no acumular factores sin verificar.
      const { data: factors } = await client.auth.mfa.listFactors();
      for (const factor of factors?.all ?? []) {
        if (factor.factor_type === 'totp' && factor.status !== 'verified') {
          await client.auth.mfa.unenroll({ factorId: factor.id });
        }
      }
      const { data, error } = await client.auth.mfa.enroll({
        factorType: 'totp',
        friendlyName: `Panel ${new Date().toISOString().slice(0, 10)}`,
      });
      if (error || !data)
        throw new AuthError('No hemos podido iniciar el alta del segundo factor.');
      return { factorId: data.id, qrCode: data.totp.qr_code, secret: data.totp.secret };
    },
    async verifyTotp(code, factorId) {
      if (!TOTP_CODE.test(code)) throw new AuthError('El código tiene 6 dígitos.');
      let id = factorId;
      if (!id) {
        const { data } = await client.auth.mfa.listFactors();
        id = data?.totp[0]?.id;
      }
      if (!id) throw new AuthError('No tienes un segundo factor activo.');
      const { error } = await client.auth.mfa.challengeAndVerify({ factorId: id, code });
      if (error) throw new AuthError('Código incorrecto o caducado. Prueba con el siguiente.');
    },
    onChange(listener) {
      const { data } = client.auth.onAuthStateChange(() => listener());
      return () => data.subscription.unsubscribe();
    },
  };
}

function defaultClient(): SupabaseClient {
  const { supabaseUrl, supabasePublishableKey } = config();
  return createClient(supabaseUrl, supabasePublishableKey, {
    auth: {
      storage: window.sessionStorage,
      storageKey: 'nemea-admin-auth',
      persistSession: true,
      autoRefreshToken: true,
      detectSessionInUrl: false,
      flowType: 'pkce',
    },
  });
}
