import { Platform } from 'react-native';

import { registerPushToken, unregisterPushToken } from './api';

/*
 * `push.ts` guarda estado de módulo (token registrado, aviso de arranque atendido): cada test lo
 * carga de cero con `jest.isolateModules`. Los mocks de abajo se comparten.
 */
const mockEnv = { expoGo: false, isDevice: true, projectId: 'eas-project' as string | undefined };
const mockNotifications = {
  getPermissionsAsync: jest.fn(),
  requestPermissionsAsync: jest.fn(),
  getExpoPushTokenAsync: jest.fn(),
  setNotificationChannelAsync: jest.fn(),
  setNotificationHandler: jest.fn(),
  getLastNotificationResponse: jest.fn(),
  addNotificationResponseReceivedListener: jest.fn(),
  addNotificationReceivedListener: jest.fn(),
  AndroidImportance: { DEFAULT: 3 },
};

jest.mock('expo', () => ({ isRunningInExpoGo: () => mockEnv.expoGo }));
jest.mock('expo-device', () => ({
  get isDevice() {
    return mockEnv.isDevice;
  },
}));
jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    get expoConfig() {
      return { extra: { eas: { projectId: mockEnv.projectId } } };
    },
    easConfig: null,
  },
}));
jest.mock('expo-notifications', () => mockNotifications);
jest.mock('./api', () => ({
  registerPushToken: jest.fn(() => Promise.resolve()),
  unregisterPushToken: jest.fn(() => Promise.resolve()),
}));

type PushModule = typeof import('./push');

function loadPush(): PushModule {
  let push: PushModule | undefined;
  jest.isolateModules(() => {
    push = jest.requireActual<PushModule>('./push');
  });
  return push as PushModule;
}

function response(id: string, url: unknown) {
  return { notification: { request: { identifier: id, content: { data: { url } } } } };
}

beforeEach(() => {
  jest.clearAllMocks();
  Object.assign(mockEnv, { expoGo: false, isDevice: true, projectId: 'eas-project' });
  Platform.OS = 'android';
  mockNotifications.getPermissionsAsync.mockResolvedValue({ status: 'undetermined' });
  mockNotifications.requestPermissionsAsync.mockResolvedValue({ status: 'granted' });
  mockNotifications.getExpoPushTokenAsync.mockResolvedValue({ data: 'ExponentPushToken[abc]' });
  mockNotifications.getLastNotificationResponse.mockReturnValue(null);
  mockNotifications.addNotificationResponseReceivedListener.mockReturnValue({ remove: jest.fn() });
  mockNotifications.addNotificationReceivedListener.mockReturnValue({ remove: jest.fn() });
});

describe('pushAvailability', () => {
  it.each([
    ['Expo Go', { expoGo: true }, 'expoGo'],
    ['simulador', { isDevice: false }, 'simulator'],
    ['sin proyecto de EAS', { projectId: undefined }, 'unconfigured'],
    ['build de desarrollo en dispositivo', {}, 'available'],
  ] as const)('%s → %s', (_, env, expected) => {
    Object.assign(mockEnv, env);

    expect(loadPush().pushAvailability()).toBe(expected);
  });
});

describe('enablePush', () => {
  it('en Expo Go no pide permiso ni toca expo-notifications', async () => {
    mockEnv.expoGo = true;

    await expect(loadPush().enablePush()).resolves.toBe(false);
    expect(mockNotifications.getPermissionsAsync).not.toHaveBeenCalled();
  });

  it('pide permiso y registra el token del dispositivo (Android crea el canal)', async () => {
    await expect(loadPush().enablePush()).resolves.toBe(true);

    expect(mockNotifications.requestPermissionsAsync).toHaveBeenCalledTimes(1);
    expect(mockNotifications.setNotificationChannelAsync).toHaveBeenCalledTimes(1);
    expect(mockNotifications.getExpoPushTokenAsync).toHaveBeenCalledWith({
      projectId: 'eas-project',
    });
    expect(registerPushToken).toHaveBeenCalledWith('ExponentPushToken[abc]', 'android');
  });

  it('si deniega el permiso no registra nada', async () => {
    mockNotifications.requestPermissionsAsync.mockResolvedValue({ status: 'denied' });

    await expect(loadPush().enablePush()).resolves.toBe(false);
    expect(registerPushToken).not.toHaveBeenCalled();
  });
});

describe('syncPushRegistration y unregisterPush', () => {
  it('al arrancar sin permiso concedido no pregunta ni registra', async () => {
    await loadPush().syncPushRegistration();

    expect(mockNotifications.requestPermissionsAsync).not.toHaveBeenCalled();
    expect(registerPushToken).not.toHaveBeenCalled();
  });

  it('con permiso renueva el registro; al cerrar sesión lo da de baja una vez', async () => {
    mockNotifications.getPermissionsAsync.mockResolvedValue({ status: 'granted' });
    const push = loadPush();

    await push.syncPushRegistration();
    await push.unregisterPush();
    await push.unregisterPush();

    expect(registerPushToken).toHaveBeenCalledTimes(1);
    expect(unregisterPushToken).toHaveBeenCalledTimes(1);
    expect(unregisterPushToken).toHaveBeenCalledWith('ExponentPushToken[abc]');
  });

  it('sin registro previo, cerrar sesión no llama a la API', async () => {
    await loadPush().unregisterPush();

    expect(unregisterPushToken).not.toHaveBeenCalled();
  });
});

describe('listenToNotifications', () => {
  it('abre el aviso que lanzó la app una sola vez', async () => {
    mockNotifications.getLastNotificationResponse.mockReturnValue(response('n1', '/friends'));
    const push = loadPush();
    const onOpen = jest.fn();

    const stop = await push.listenToNotifications({ onOpen, onReceive: jest.fn() });
    stop();
    await push.listenToNotifications({ onOpen, onReceive: jest.fn() });

    expect(onOpen).toHaveBeenCalledTimes(1);
    expect(onOpen).toHaveBeenCalledWith('/friends');
  });

  it('reenvía toques y avisos recibidos; al parar deja de escuchar', async () => {
    const onOpen = jest.fn();
    const onReceive = jest.fn();
    const stop = await loadPush().listenToNotifications({ onOpen, onReceive });

    const [[onTap]] = mockNotifications.addNotificationResponseReceivedListener.mock.calls as [
      [(r: unknown) => void],
    ];
    const [[onReceived]] = mockNotifications.addNotificationReceivedListener.mock.calls as [
      [() => void],
    ];
    onTap(response('n2', '/ranking?tab=friends'));
    onReceived();
    stop();

    expect(onOpen).toHaveBeenCalledWith('/ranking?tab=friends');
    expect(onReceive).toHaveBeenCalledTimes(1);
    const [tapSubscription] = mockNotifications.addNotificationResponseReceivedListener.mock
      .results as unknown as [{ value: { remove: jest.Mock } }];
    expect(tapSubscription.value.remove).toHaveBeenCalledTimes(1);
  });

  it('en Expo Go no escucha nada', async () => {
    mockEnv.expoGo = true;

    const stop = await loadPush().listenToNotifications({
      onOpen: jest.fn(),
      onReceive: jest.fn(),
    });
    stop();

    expect(mockNotifications.setNotificationHandler).not.toHaveBeenCalled();
  });
});
