import { NBSP } from '@/shared/util/format';

import { rules } from './__fixtures__/rules';
import { GUIDE_SECTION_KEYS, guideSections, isGuideSectionKey } from './content';

const text = (key: string) =>
  guideSections(rules)
    .find((section) => section.key === key)
    ?.paragraphs.join(' ') ?? '';

describe('guideSections', () => {
  it('tiene todas las secciones, en orden', () => {
    expect(guideSections(rules).map((section) => section.key)).toEqual([...GUIDE_SECTION_KEYS]);
  });

  it('deja XP, niveles y logros para el final', () => {
    expect(GUIDE_SECTION_KEYS.slice(-2)).toEqual(['xp', 'achievements']);
  });

  it('habla de la hora de España, no de Madrid', () => {
    expect(text('league')).toContain('(hora de España)');
    expect(text('league')).not.toContain('Madrid');
  });

  it('usa las cifras de la API, sin huecos ni NaN', () => {
    const all = guideSections(rules)
      .flatMap((section) => [section.title, ...section.paragraphs])
      .join(' ');
    expect(all).not.toMatch(/undefined|NaN|null/);
    expect(text('league')).toContain(`3${NBSP}retos de Liga`);
    expect(text('ranking')).toContain(`120${NBSP}pts`);
    expect(text('ranking')).toContain(`top 5${NBSP}%, 95${NBSP}pts`);
    expect(text('coins')).toContain('450');
    expect(text('xp')).toContain(`nivel 2: 100${NBSP}XP`);
    expect(text('diamonds')).toContain('200');
  });

  it('nunca promete premios reales ni ventaja por pagar', () => {
    expect(text('diamonds')).toContain('no se pueden comprar');
    expect(text('diamonds')).toContain('llegará pronto');
    expect(text('premium')).toContain('Pagar nunca te sube en el ranking');
    expect(text('diamonds')).not.toMatch(/premio|dinero|canjea/i);
  });

  it('valida la sección de un enlace', () => {
    expect(isGuideSectionKey('league')).toBe(true);
    expect(isGuideSectionKey('hack')).toBe(false);
    expect(isGuideSectionKey(undefined)).toBe(false);
  });
});
