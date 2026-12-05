import { fileURLToPath, URL } from 'node:url';

import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv, type Plugin } from 'vite';

import { securityHeaders, type HeaderOrigins } from './security-headers.ts';

/** Publica `_headers` (formato Netlify/Cloudflare Pages) con la política de producción. */
function headersFile(origins: HeaderOrigins): Plugin {
  return {
    name: 'nemea-security-headers-file',
    apply: 'build',
    generateBundle() {
      const lines = Object.entries(securityHeaders(origins)).map(([k, v]) => `  ${k}: ${v}`);
      this.emitFile({ type: 'asset', fileName: '_headers', source: `/*\n${lines.join('\n')}\n` });
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  const origins: HeaderOrigins = {
    apiUrl: env.VITE_API_URL || 'http://localhost:8000',
    supabaseUrl: env.VITE_SUPABASE_URL || 'https://example.supabase.co',
  };
  return {
    plugins: [react(), headersFile(origins)],
    resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
    server: { port: 5173, strictPort: true, headers: securityHeaders(origins, true) },
    preview: { port: 4173, strictPort: true, headers: securityHeaders(origins) },
    // supabase-js ocupa la mayor parte del bundle; para un panel interno no compensa trocearlo.
    build: { sourcemap: false, target: 'es2022', chunkSizeWarningLimit: 600 },
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: ['./src/test/setup.ts'],
      env: {
        VITE_API_URL: 'http://localhost:8000',
        VITE_SUPABASE_URL: 'https://example.supabase.co',
        VITE_SUPABASE_PUBLISHABLE_KEY: 'sb_publishable_test',
      },
    },
  };
});
