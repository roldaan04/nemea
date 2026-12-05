/**
 * Cabeceras de seguridad del panel (ADR 0012). Una sola fuente para el servidor de desarrollo,
 * `vite preview` y el archivo `_headers` que se publica con el build (hosting estático).
 *
 * - CSP estricta: solo scripts y estilos propios; conexiones solo a la API y a Supabase; vídeo
 *   solo desde Supabase Storage; sin iframes (clickjacking) ni `<object>`.
 * - Sin referer: los enlaces firmados de los vídeos no se filtran a terceros.
 * - En desarrollo, Vite inyecta scripts y estilos en línea y usa WebSocket (HMR): se relaja SOLO
 *   ahí. El build y `preview` usan la política de producción.
 */

export type HeaderOrigins = { apiUrl: string; supabaseUrl: string };

const origin = (url: string): string => new URL(url).origin;

export function contentSecurityPolicy({ apiUrl, supabaseUrl }: HeaderOrigins, dev = false) {
  const supabase = origin(supabaseUrl);
  const directives: Record<string, string[]> = {
    'default-src': ["'none'"],
    'script-src': dev ? ["'self'", "'unsafe-inline'"] : ["'self'"],
    'style-src': dev ? ["'self'", "'unsafe-inline'"] : ["'self'"],
    'font-src': ["'self'"],
    // `data:`: el QR del alta del segundo factor llega como imagen SVG en data URL.
    'img-src': ["'self'", 'data:'],
    'media-src': [supabase],
    'connect-src': ["'self'", origin(apiUrl), supabase, ...(dev ? ['ws:'] : [])],
    'base-uri': ["'none'"],
    'form-action': ["'self'"],
    'frame-ancestors': ["'none'"],
    'object-src': ["'none'"],
    'manifest-src': ["'self'"],
  };
  return Object.entries(directives)
    .map(([name, values]) => `${name} ${values.join(' ')}`)
    .join('; ');
}

export function securityHeaders(origins: HeaderOrigins, dev = false): Record<string, string> {
  return {
    'Content-Security-Policy': contentSecurityPolicy(origins, dev),
    'X-Frame-Options': 'DENY',
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'no-referrer',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=()',
    'Cross-Origin-Opener-Policy': 'same-origin',
    'X-Robots-Tag': 'noindex, nofollow',
    ...(dev ? {} : { 'Strict-Transport-Security': 'max-age=63072000; includeSubDomains' }),
  };
}
