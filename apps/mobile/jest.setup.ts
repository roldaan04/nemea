// Mocks globales de módulos nativos sin implementación en Jest.
jest.mock('@react-native-community/netinfo', () =>
  // Mock oficial de la librería. Las factorías de jest.mock no admiten `import`.
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  require('@react-native-community/netinfo/jest/netinfo-mock.js'),
);
