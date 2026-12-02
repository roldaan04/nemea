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

// expo-camera es nativo. `CameraView` expone `recordAsync`/`stopRecording` por ref: la grabación
// termina cuando el test llama a `stopRecording` (como en el dispositivo).
jest.mock('expo-camera', () => {
  const { createElement, forwardRef, useImperativeHandle } = jest.requireActual('react');
  const { View } = jest.requireActual('react-native');
  const camera = {
    recordAsync: jest.fn(),
    stopRecording: jest.fn(),
    permission: { granted: true, canAskAgain: true, status: 'granted' },
    requestPermission: jest.fn(async () => undefined),
  };
  let finish: ((video: { uri: string } | undefined) => void) | null = null;
  camera.recordAsync.mockImplementation(
    () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  );
  camera.stopRecording.mockImplementation(() => finish?.({ uri: 'file:///cache/intento.mov' }));
  const CameraView = forwardRef((props: object, ref: unknown) => {
    useImperativeHandle(ref, () => ({
      recordAsync: camera.recordAsync,
      stopRecording: camera.stopRecording,
    }));
    return createElement(View, { testID: 'camera-view', ...props });
  });
  return {
    __camera: camera,
    CameraView,
    useCameraPermissions: () => [camera.permission, camera.requestPermission],
  };
});

// expo-file-system es nativo: `File#upload` se simula por test.
jest.mock('expo-file-system', () => {
  const upload = jest.fn(async () => ({ status: 200, body: '', headers: {} }));
  return {
    __upload: upload,
    File: jest.fn().mockImplementation((uri: string) => ({ uri, upload })),
  };
});
