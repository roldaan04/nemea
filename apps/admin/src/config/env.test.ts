import { ConfigError, parseConfig } from './env';

const valid = {
  VITE_API_URL: 'https://api.example.com/',
  VITE_SUPABASE_URL: 'https://abc.supabase.co',
  VITE_SUPABASE_PUBLISHABLE_KEY: 'sb_publishable_abc',
};

describe('parseConfig', () => {
  it('acepta una configuración pública válida y normaliza la barra final', () => {
    expect(parseConfig(valid)).toEqual({
      apiUrl: 'https://api.example.com',
      supabaseUrl: 'https://abc.supabase.co',
      supabasePublishableKey: 'sb_publishable_abc',
      idleTimeoutMs: 15 * 60_000,
    });
  });

  it('permite http solo en localhost', () => {
    expect(parseConfig({ ...valid, VITE_API_URL: 'http://localhost:8000' }).apiUrl).toBe(
      'http://localhost:8000',
    );
    expect(() => parseConfig({ ...valid, VITE_API_URL: 'http://api.example.com' })).toThrow(
      ConfigError,
    );
  });

  it.each([
    ['sb_secret_abc'],
    ['eyJhbGciOiJIUzI1NiJ9.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.firma'],
    ['cualquier-otra-cosa'],
  ])('rechaza claves que no son publicables: %s', (key) => {
    expect(() => parseConfig({ ...valid, VITE_SUPABASE_PUBLISHABLE_KEY: key })).toThrow(
      ConfigError,
    );
  });

  it.each(['0', '121', '1.5', 'abc'])(
    'rechaza un tiempo de inactividad fuera de rango: %s',
    (v) => {
      expect(() => parseConfig({ ...valid, VITE_IDLE_TIMEOUT_MINUTES: v })).toThrow(ConfigError);
    },
  );

  it('exige las URLs', () => {
    expect(() => parseConfig({ ...valid, VITE_API_URL: undefined })).toThrow('Falta VITE_API_URL');
  });
});
