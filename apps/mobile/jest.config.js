// Tests deterministas respecto a la hora local (fechas de reinicio de Liga, temporadas).
// Zona de negocio propuesta (decisiones-pendientes #1); los workers heredan esta variable.
process.env.TZ = 'Europe/Madrid';

/** @type {import('jest').Config} */
module.exports = {
  // jest-expo 58 ya define transformIgnorePatterns (incluye expo-router/standard-navigation y
  // react-native-*). No lo sobrescribimos.
  preset: 'jest-expo',
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    // El registro de iconos importa cada icono de Phosphor por su fuente TSX (ADR 0010), que el
    // transform de jest-expo no procesa en node_modules; en tests usamos el build CommonJS
    // equivalente que publica el propio paquete.
    '^phosphor-react-native/src/icons/(.*)$':
      '<rootDir>/node_modules/phosphor-react-native/lib/commonjs/icons/$1.js',
  },
  setupFiles: ['<rootDir>/jest.setup.ts'],
  // `scripts/` son scripts de Node con su propio runner (`npm run test:scripts`, node --test).
  testPathIgnorePatterns: ['/node_modules/', '/.expo/', '<rootDir>/scripts/'],
};
