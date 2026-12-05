import { safeVideoUrl } from './video';

const supabase = 'https://abc.supabase.co';

describe('safeVideoUrl', () => {
  it('acepta enlaces firmados del Storage del proyecto', () => {
    const url = 'https://abc.supabase.co/storage/v1/object/sign/videos/a.mp4?token=x';
    expect(safeVideoUrl(url, supabase)).toBe(url);
  });

  it.each([
    ['otro origen', 'https://evil.example.com/a.mp4'],
    ['subdominio parecido', 'https://abc.supabase.co.evil.com/a.mp4'],
    ['http', 'http://abc.supabase.co/a.mp4'],
    ['javascript', 'javascript:alert(1)'],
    ['data', 'data:video/mp4;base64,AAAA'],
    ['no URL', 'no-es-una-url'],
  ])('rechaza %s', (_, url) => {
    expect(safeVideoUrl(url, supabase)).toBeNull();
  });

  it('sin vídeo devuelve null', () => {
    expect(safeVideoUrl(null, supabase)).toBeNull();
  });
});
