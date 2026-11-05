/// <reference types="node" />
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { colors, palette } from './tokens';

/** Luminancia relativa WCAG 2.x de un color #RRGGBB. */
function luminance(hex: string): number {
  const channels = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const [r, g, b] = channels.map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * (r ?? 0) + 0.7152 * (g ?? 0) + 0.0722 * (b ?? 0);
}

function contrast(foreground: string, background: string): number {
  const [light, dark] = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return ((light ?? 0) + 0.05) / ((dark ?? 0) + 0.05);
}

const AA_TEXT = 4.5;
const AA_LARGE_OR_UI = 3;

describe('tokens', () => {
  it('es idéntico a la copia de referencia de la skill nemea-design', () => {
    const appTokens = readFileSync(join(__dirname, 'tokens.ts'), 'utf8');
    const skillTokens = readFileSync(
      join(__dirname, '../../../../../.claude/skills/nemea-design/assets/tokens.ts'),
      'utf8',
    );
    expect(appTokens).toBe(skillTokens);
  });

  // Tabla de contraste de nemea-design §1: si alguien cambia la paleta, este test lo vigila.
  describe('contraste WCAG', () => {
    it.each([
      ['text', 'bg', palette.text, palette.bg],
      ['text', 'surface', palette.text, palette.surface],
      ['textMuted', 'bg', palette.textMuted, palette.bg],
      ['textMuted', 'surface', palette.textMuted, palette.surface],
      ['primary', 'bg', palette.primary, palette.bg],
      ['onPrimary', 'primary', palette.onPrimary, palette.primary],
      ['coins', 'surface', palette.coins, palette.surface],
      ['diamonds', 'surface', palette.diamonds, palette.surface],
      ['ranking', 'surface', palette.ranking, palette.surface],
      ['xp', 'surface', palette.xp, palette.surface],
      ['danger', 'bg', palette.danger, palette.bg],
      ['danger', 'surface', palette.danger, palette.surface],
    ])('%s sobre %s cumple AA para texto normal (≥ 4.5:1)', (_fg, _bg, fg, bg) => {
      expect(contrast(fg, bg)).toBeGreaterThanOrEqual(AA_TEXT);
    });

    it('secondary sobre surface solo vale para bordes, iconos o texto ≥ 18 px', () => {
      const ratio = contrast(palette.secondary, palette.surface);
      expect(ratio).toBeGreaterThanOrEqual(AA_LARGE_OR_UI);
      expect(ratio).toBeLessThan(AA_TEXT);
    });
  });

  it('deriva los colores con alfa en formato #RRGGBBAA', () => {
    expect(colors.border).toMatch(/^#[0-9A-Fa-f]{8}$/);
    expect(colors.border.startsWith(palette.secondary)).toBe(true);
    expect(colors.primarySoft.startsWith(palette.primary)).toBe(true);
  });
});
