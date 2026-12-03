// https://docs.expo.dev/guides/using-eslint/
const { defineConfig } = require('eslint/config');
const expoConfig = require('eslint-config-expo/flat');
const prettierConfig = require('eslint-config-prettier');

// Regla 7 de CLAUDE.md: ningún color fuera de los tokens del tema.
const HEX_COLOR = '/^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/';
// Regla 8 de CLAUDE.md: el nombre de marca solo vive en src/shared/brand.ts.
// Sensible a mayúsculas: el nombre visible es «NEMEA»; slugs como `nemea-design` no cuentan.
const BRAND_NAME = '/\\bNEMEA\\b/';

const noHexColors = [
  {
    selector: `Literal[value=${HEX_COLOR}]`,
    message: 'Color literal prohibido: usa los tokens de @/shared/theme (CLAUDE.md, regla 7).',
  },
];
const noBrandName = [
  {
    selector: `Literal[value=${BRAND_NAME}]`,
    message: 'Nombre de marca literal prohibido: usa APP_NAME de @/shared/brand (regla 8).',
  },
  {
    selector: `JSXText[value=${BRAND_NAME}]`,
    message: 'Nombre de marca literal prohibido: usa APP_NAME de @/shared/brand (regla 8).',
  },
];

// La configuración pública (EXPO_PUBLIC_*) se lee y valida solo en src/shared/config/env.ts.
const noProcessEnv = [
  {
    selector: "MemberExpression[object.name='process'][property.name='env']",
    message: 'Lee la configuración desde @/shared/config/env (validada), no de process.env.',
  },
];

module.exports = defineConfig([
  expoConfig,
  prettierConfig,
  {
    ignores: ['dist/*', '.expo/*', 'coverage/*', 'expo-env.d.ts'],
  },
  {
    files: ['**/*.{ts,tsx}'],
    rules: {
      'no-restricted-syntax': ['error', ...noHexColors, ...noBrandName, ...noProcessEnv],
    },
  },
  {
    files: ['src/shared/config/env.ts'],
    rules: { 'no-restricted-syntax': ['error', ...noHexColors, ...noBrandName] },
  },
  {
    // La fuente de verdad de colores puede contener hex (pero no el nombre de marca).
    files: ['src/shared/theme/tokens.ts'],
    rules: { 'no-restricted-syntax': ['error', ...noBrandName, ...noProcessEnv] },
  },
  {
    // La fuente de verdad de marca puede contener el nombre (pero no colores).
    files: ['src/shared/brand.ts'],
    rules: { 'no-restricted-syntax': ['error', ...noHexColors, ...noProcessEnv] },
  },
  {
    // app.config.ts corre en Node al compilar: lee variables de build (EAS_PROJECT_ID) que no
    // son EXPO_PUBLIC_* ni llegan al bundle.
    files: ['app.config.ts'],
    rules: { 'no-restricted-syntax': ['error', ...noHexColors, ...noBrandName] },
  },
]);
