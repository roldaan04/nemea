import { z } from 'zod';

/**
 * Configuración pública de la app (variables `EXPO_PUBLIC_*`, incrustadas en el bundle).
 *
 * Todo lo que va aquí es PÚBLICO: nunca una clave secreta. Por eso se rechaza explícitamente
 * cualquier clave `sb_secret_…`. Expo solo incrusta `process.env.EXPO_PUBLIC_X` con acceso
 * literal, así que las variables se leen una a una (ESLint impide leer `process.env` fuera de
 * este archivo).
 */
export type AppEnv = {
  apiUrl: string;
  supabaseUrl: string;
  supabasePublishableKey: string;
};

export type RawEnv = Record<keyof AppEnv, string | undefined>;

export type EnvResult = { ok: true; env: AppEnv } | { ok: false; errors: string[] };

const VARIABLE_NAMES: Record<keyof AppEnv, string> = {
  apiUrl: 'EXPO_PUBLIC_API_URL',
  supabaseUrl: 'EXPO_PUBLIC_SUPABASE_URL',
  supabasePublishableKey: 'EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY',
};

const httpUrl = z
  .string()
  .regex(/^https?:\/\/[^\s/]+/, 'debe ser una URL http(s) válida')
  .transform((value) => value.replace(/\/+$/, ''));

const schema = z.object({
  apiUrl: httpUrl,
  supabaseUrl: httpUrl,
  supabasePublishableKey: z
    .string()
    .refine((value) => !value.startsWith('sb_secret_'), {
      message: 'es una clave SECRETA: nunca debe estar en la app (usa la sb_publishable_…)',
    })
    .refine((value) => value.startsWith('sb_publishable_'), {
      message: 'debe ser la clave publicable nueva (sb_publishable_…)',
    }),
});

/** Valida la configuración y devuelve errores legibles con el nombre de cada variable. */
export function parseEnv(raw: RawEnv): EnvResult {
  const errors: string[] = [];
  for (const [field, name] of Object.entries(VARIABLE_NAMES) as [keyof AppEnv, string][]) {
    if (!raw[field]?.trim()) errors.push(`${name}: falta (obligatoria)`);
  }
  if (errors.length > 0) return { ok: false, errors };

  const result = schema.safeParse(raw);
  if (result.success) return { ok: true, env: result.data };
  return {
    ok: false,
    errors: result.error.issues.map((issue) => {
      const field = issue.path[0] as keyof AppEnv;
      return `${VARIABLE_NAMES[field]}: ${issue.message}`;
    }),
  };
}

export const envResult: EnvResult = parseEnv({
  apiUrl: process.env.EXPO_PUBLIC_API_URL,
  supabaseUrl: process.env.EXPO_PUBLIC_SUPABASE_URL,
  supabasePublishableKey: process.env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
});

/** Configuración validada. Lanza si es inválida (la UI muestra antes la pantalla de error). */
export function requireEnv(): AppEnv {
  if (!envResult.ok) {
    throw new Error(`Configuración inválida:\n${envResult.errors.join('\n')}`);
  }
  return envResult.env;
}
