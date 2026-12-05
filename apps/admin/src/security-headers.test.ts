import { contentSecurityPolicy, securityHeaders } from '../security-headers';

const origins = { apiUrl: 'https://api.example.com', supabaseUrl: 'https://abc.supabase.co' };

describe('cabeceras de seguridad', () => {
  it('la CSP de producción es estricta', () => {
    const csp = contentSecurityPolicy(origins, false);
    expect(csp).toContain("default-src 'none'");
    expect(csp).toContain("script-src 'self'");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).toContain("object-src 'none'");
    expect(csp).toContain('media-src https://abc.supabase.co');
    expect(csp).toContain('connect-src');
    expect(csp).toContain('https://api.example.com');
    expect(csp).not.toContain('unsafe-inline');
    expect(csp).not.toContain('unsafe-eval');
  });

  it('incluye HSTS, noindex y anti-iframe fuera de desarrollo', () => {
    const headers = securityHeaders(origins, false);
    expect(headers['Strict-Transport-Security']).toBeDefined();
    expect(headers['X-Frame-Options']).toBe('DENY');
    expect(headers['X-Robots-Tag']).toContain('noindex');
    expect(headers['Referrer-Policy']).toBe('no-referrer');
    expect(securityHeaders(origins, true)['Strict-Transport-Security']).toBeUndefined();
  });
});
