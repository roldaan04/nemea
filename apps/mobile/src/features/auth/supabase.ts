// Polyfill de URL que recomienda la guía oficial de supabase-js para React Native.
import 'react-native-url-polyfill/auto';

import { createClient, type SupabaseClient } from '@supabase/supabase-js';

import { requireEnv } from '@/shared/config/env';

import { secureSessionStorage } from './secureSessionStorage';

let client: SupabaseClient | null = null;

/**
 * Cliente de Supabase. En NEMEA solo se usa Supabase **Auth**: todos los datos van por nuestra
 * API. Usa la clave publicable (pública por diseño) y guarda la sesión en SecureStore.
 */
export function getSupabase(): SupabaseClient {
  if (!client) {
    const env = requireEnv();
    client = createClient(env.supabaseUrl, env.supabasePublishableKey, {
      auth: {
        storage: secureSessionStorage,
        persistSession: true,
        autoRefreshToken: true,
        // En móvil no hay URL que inspeccionar; los enlaces de respaldo se tratan a mano.
        detectSessionInUrl: false,
        flowType: 'pkce',
      },
    });
  }
  return client;
}
