/** @type {import('jest').Config} */
module.exports = {
  // jest-expo 58 ya define transformIgnorePatterns (incluye expo-router/standard-navigation y
  // react-native-*). No lo sobrescribimos: solo se amplía cuando un paquete ESM lo exija.
  preset: 'jest-expo',
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
  },
  testPathIgnorePatterns: ['/node_modules/', '/.expo/'],
};
