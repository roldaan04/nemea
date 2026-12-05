/**
 * Configuración pública del panel, validada al arrancar (ADR 0012). Todo `VITE_*` acaba en el
 * JavaScript del navegador: aquí solo se aceptan valores públicos y se rechaza cualquier cosa con
 * forma de secreto, para que un error de configuración no exponga una clave.
 */

export type AdminConfig = {
  apiUrl: string;
  supabaseUrl: string;
  supabasePublishableKey: string;
  idleTimeoutMs: number;
};

const DEFAULT_IDLE_MINUTES = 15;
const MAX_IDLE_MINUTES = 120;
const LOCAL = /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/;
const JWT_LIKE = /^eyJ[\w-]+\.eyJ[\w-]+\./;

export class ConfigError extends Error {
  override name = 'ConfigError';
}

function url(name: string, value: string | undefined): string {
  if (!value) throw new ConfigError(`Falta ${name}`);
  const trimmed = value.replace(/\/+$/, '');
  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new ConfigError(`${name} no es una URL válida`);
  }
  if (parsed.protocol !== 'https:' && !LOCAL.test(parsed.origin)) {
    throw new ConfigError(`${name} debe usar https:// (o http://localhost en desarrollo)`);
  }
  return trimmed;
}

export function parseConfig(raw: Record<string, string | undefined>): AdminConfig {
  const key = raw.VITE_SUPABASE_PUBLISHABLE_KEY ?? '';
  if (key.startsWith('sb_secret_') || JWT_LIKE.test(key)) {
    throw new ConfigError(
      'VITE_SUPABASE_PUBLISHABLE_KEY parece una clave secreta: nunca en la web',
    );
  }
  if (!key.startsWith('sb_publishable_')) {
    throw new ConfigError(
      'VITE_SUPABASE_PUBLISHABLE_KEY debe ser la clave publicable (sb_publishable_…)',
    );
  }
  const idle = Number(raw.VITE_IDLE_TIMEOUT_MINUTES ?? DEFAULT_IDLE_MINUTES);
  if (!Number.isInteger(idle) || idle < 1 || idle > MAX_IDLE_MINUTES) {
    throw new ConfigError(
      `VITE_IDLE_TIMEOUT_MINUTES debe ser un entero entre 1 y ${MAX_IDLE_MINUTES}`,
    );
  }
  return {
    apiUrl: url('VITE_API_URL', raw.VITE_API_URL),
    supabaseUrl: url('VITE_SUPABASE_URL', raw.VITE_SUPABASE_URL),
    supabasePublishableKey: key,
    idleTimeoutMs: idle * 60_000,
  };
}

let cached: AdminConfig | null = null;

/** Configuración del entorno (se valida una vez). Lanza `ConfigError` si algo no vale. */
export function config(): AdminConfig {
  cached ??= parseConfig(import.meta.env as Record<string, string | undefined>);
  return cached;
}
