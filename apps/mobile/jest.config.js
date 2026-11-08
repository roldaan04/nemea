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
    // lucide-react-native resuelve a un build .mjs (condición "react-native") que el transform
    // de jest-expo no procesa; en tests usamos el build CommonJS que publica el propio paquete.
    '^lucide-react-native$':
      '<rootDir>/node_modules/lucide-react-native/dist/cjs/lucide-react-native.js',
  },
  setupFiles: ['<rootDir>/jest.setup.ts'],
  // `scripts/` son scripts de Node con su propio runner (`npm run test:scripts`, node --test).
  testPathIgnorePatterns: ['/node_modules/', '/.expo/', '<rootDir>/scripts/'],
};
