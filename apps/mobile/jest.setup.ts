// Mocks globales de módulos nativos sin implementación en Jest.
jest.mock('@react-native-community/netinfo', () =>
  // Mock oficial de la librería. Las factorías de jest.mock no admiten `import`.
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  require('@react-native-community/netinfo/jest/netinfo-mock.js'),
);

// expo-crypto es nativo: en Jest, UUID v4 de Node (también criptográficamente seguro).
jest.mock('expo-crypto', () => ({
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  randomUUID: () => require('node:crypto').randomUUID(),
}));
