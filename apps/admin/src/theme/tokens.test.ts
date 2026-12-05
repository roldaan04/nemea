import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { themeVariables } from './theme';
import { palette } from './tokens';

describe('tokens del panel', () => {
  it('son una copia idéntica de los del móvil', () => {
    const read = (path: string) => readFileSync(resolve(__dirname, path), 'utf8');
    expect(read('./tokens.ts')).toBe(read('../../../mobile/src/shared/theme/tokens.ts'));
  });

  it('se exponen como variables CSS', () => {
    const vars = themeVariables();
    expect(vars['--color-primary']).toBe(palette.primary);
    expect(vars['--space-4']).toBe('16px');
    expect(vars['--font-h2-family']).toContain('Sora');
    expect(vars['--border-hairline']).toBe('1px');
  });
});
