import { parseEnv, type RawEnv } from './env';

const VALID: RawEnv = {
  apiUrl: 'http://192.168.1.50:8000/',
  supabaseUrl: 'https://abc.supabase.co',
  supabasePublishableKey: 'sb_publishable_abc123',
};

describe('parseEnv', () => {
  it('acepta una configuración válida y normaliza las URLs', () => {
    const result = parseEnv(VALID);

    expect(result).toEqual({
      ok: true,
      env: { ...VALID, apiUrl: 'http://192.168.1.50:8000' },
    });
  });

  it('nombra cada variable obligatoria que falta', () => {
    const result = parseEnv({ apiUrl: undefined, supabaseUrl: ' ', supabasePublishableKey: '' });

    expect(result).toEqual({
      ok: false,
      errors: [
        'EXPO_PUBLIC_API_URL: falta (obligatoria)',
        'EXPO_PUBLIC_SUPABASE_URL: falta (obligatoria)',
        'EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY: falta (obligatoria)',
      ],
    });
  });

  it('rechaza una clave secreta: nunca debe llegar al bundle', () => {
    const result = parseEnv({ ...VALID, supabasePublishableKey: 'sb_secret_leak' });

    expect(result.ok).toBe(false);
    expect(!result.ok && result.errors[0]).toMatch(
      /EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY: es una clave SECRETA/,
    );
  });

  it('rechaza la clave anon antigua y URLs sin protocolo', () => {
    const result = parseEnv({
      ...VALID,
      apiUrl: 'localhost:8000',
      supabasePublishableKey: 'eyJhbGciOiJIUzI1NiJ9.legacy',
    });

    expect(!result.ok && result.errors).toEqual([
      'EXPO_PUBLIC_API_URL: debe ser una URL http(s) válida',
      'EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY: debe ser la clave publicable nueva (sb_publishable_…)',
    ]);
  });
});
