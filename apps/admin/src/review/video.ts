/**
 * Solo se reproducen vídeos servidos por Supabase Storage del proyecto configurado (ADR 0012):
 * una respuesta manipulada no puede hacer que el panel cargue contenido de otro origen. La CSP
 * (`media-src`) lo bloquea igualmente; esto evita además mostrar un reproductor roto.
 */
export function safeVideoUrl(url: string | null, supabaseUrl: string): string | null {
  if (!url) return null;
  try {
    const parsed = new URL(url);
    return parsed.protocol === 'https:' && parsed.origin === new URL(supabaseUrl).origin
      ? parsed.toString()
      : null;
  } catch {
    return null;
  }
}
