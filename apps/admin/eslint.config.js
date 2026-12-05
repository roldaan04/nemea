import js from '@eslint/js';
import prettierConfig from 'eslint-config-prettier';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';
import tseslint from 'typescript-eslint';

const HEX_COLOR = '/^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/';

export default tseslint.config(
  { ignores: ['dist', 'coverage', 'src/api/schema.d.ts'] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  {
    files: ['**/*.{ts,tsx}'],
    languageOptions: { globals: globals.browser },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'no-restricted-syntax': [
        'error',
        {
          // Seguridad (ADR 0012): nunca HTML sin escapar.
          selector: "JSXAttribute[name.name='dangerouslySetInnerHTML']",
          message: 'Prohibido dangerouslySetInnerHTML en el panel (riesgo de XSS).',
        },
        {
          selector: "MemberExpression[property.name='innerHTML']",
          message: 'Prohibido innerHTML en el panel (riesgo de XSS).',
        },
        {
          selector: `Literal[value=${HEX_COLOR}]`,
          message: 'Color literal prohibido: usa los tokens del tema (CLAUDE.md, regla 9).',
        },
      ],
      'no-eval': 'error',
      'no-implied-eval': 'error',
    },
  },
  {
    // La configuración pública se lee y valida solo en src/config/env.ts.
    files: ['src/**/*.{ts,tsx}'],
    ignores: ['src/config/env.ts', 'src/**/*.test.{ts,tsx}', 'src/test/**'],
    rules: {
      'no-restricted-properties': [
        'error',
        { object: 'import', property: 'meta', message: 'Lee la configuración desde @/config/env.' },
      ],
    },
  },
  {
    files: ['src/theme/tokens.ts'],
    rules: { 'no-restricted-syntax': 'off' },
  },
  prettierConfig,
);
