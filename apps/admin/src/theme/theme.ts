import { borderWidth, colors, interaction, radius, space, typography } from './tokens';

/**
 * Los tokens del móvil (copia idéntica, lo comprueba un test) como variables CSS, para que el
 * panel no tenga colores ni medidas sueltas (CLAUDE.md, regla 9).
 */
const FONT_FAMILY: Record<string, string> = {
  Sora_700Bold: "'Sora', system-ui, sans-serif",
  Sora_600SemiBold: "'Sora', system-ui, sans-serif",
  Inter_400Regular: "'Inter', system-ui, sans-serif",
  Inter_500Medium: "'Inter', system-ui, sans-serif",
  Inter_600SemiBold: "'Inter', system-ui, sans-serif",
};
const FONT_WEIGHT: Record<string, number> = {
  Sora_700Bold: 700,
  Sora_600SemiBold: 600,
  Inter_400Regular: 400,
  Inter_500Medium: 500,
  Inter_600SemiBold: 600,
};

export function themeVariables(): Record<string, string> {
  const vars: Record<string, string> = {};
  for (const [name, value] of Object.entries(colors)) {
    if (typeof value === 'string') vars[`--color-${name}`] = value;
  }
  for (const [name, value] of Object.entries(space)) vars[`--space-${name}`] = `${value}px`;
  for (const [name, value] of Object.entries(radius)) vars[`--radius-${name}`] = `${value}px`;
  for (const [name, value] of Object.entries(borderWidth)) vars[`--border-${name}`] = `${value}px`;
  vars['--opacity-disabled'] = String(interaction.disabledOpacity);
  for (const [name, style] of Object.entries(typography)) {
    vars[`--font-${name}-family`] = FONT_FAMILY[style.fontFamily] ?? 'system-ui, sans-serif';
    vars[`--font-${name}-weight`] = String(FONT_WEIGHT[style.fontFamily] ?? 400);
    vars[`--font-${name}-size`] = `${style.fontSize}px`;
    vars[`--font-${name}-line`] = `${style.lineHeight}px`;
  }
  return vars;
}

export function applyTheme(root: HTMLElement = document.documentElement): void {
  for (const [name, value] of Object.entries(themeVariables())) root.style.setProperty(name, value);
}
