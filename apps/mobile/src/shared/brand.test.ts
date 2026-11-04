import {
  ANDROID_PACKAGE,
  APP_NAME,
  APP_SCHEME,
  APP_SLOGAN,
  APP_SLOGAN_PARTS,
  APP_SLUG,
  IOS_BUNDLE_ID,
} from './brand';

const REVERSE_DOMAIN = /^[a-z][a-z0-9]*(\.[a-z][a-z0-9_]*){2,}$/;

describe('brand', () => {
  it('define nombre y slug no vacíos', () => {
    expect(APP_NAME.trim()).not.toBe('');
    expect(APP_SLUG).toMatch(/^[a-z0-9-]+$/);
  });

  it('usa un scheme válido para deep links (minúsculas, sin "://")', () => {
    expect(APP_SCHEME).toMatch(/^[a-z][a-z0-9+.-]*$/);
  });

  it('usa identificadores de tienda en formato de dominio inverso', () => {
    expect(IOS_BUNDLE_ID).toMatch(REVERSE_DOMAIN);
    expect(ANDROID_PACKAGE).toMatch(REVERSE_DOMAIN);
  });

  it('compone el slogan a partir de sus tres partes', () => {
    expect(APP_SLOGAN_PARTS).toHaveLength(3);
    expect(APP_SLOGAN).toBe(APP_SLOGAN_PARTS.join(' '));
  });
});
