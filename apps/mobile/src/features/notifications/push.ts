import { isRunningInExpoGo } from 'expo';
import Constants from 'expo-constants';
import * as Device from 'expo-device';
import { Platform } from 'react-native';

import { registerPushToken, unregisterPushToken } from './api';

/*
 * Avisos push con expo-notifications (Fase 7, ADR 0008).
 *
 * - En Expo Go no hay push remoto (Android lo eliminó en el SDK 53): ahí se usa solo el feed.
 *   `expo-notifications` se importa de forma perezosa para no tocarlo nunca en Expo Go.
 * - Necesita el id del proyecto de EAS (`extra.eas.projectId`, ver app.config.ts) y un
 *   dispositivo físico.
 * - El permiso se pide SOLO cuando el usuario pulsa «Activar avisos»; al arrancar, si ya estaba
 *   concedido, se vuelve a registrar el token (puede cambiar).
 */
export type PushAvailability = 'expoGo' | 'simulator' | 'unconfigured' | 'available';
export type PushPermission = 'granted' | 'denied' | 'undetermined';

const ANDROID_CHANNEL = 'default';
let registeredToken: string | null = null;
// El aviso que abrió la app se atiende una vez (la escucha se vuelve a montar al iniciar sesión).
let handledLaunchId: string | null = null;

function projectId(): string | undefined {
  const extra = Constants.expoConfig?.extra as { eas?: { projectId?: string } } | undefined;
  return extra?.eas?.projectId ?? Constants.easConfig?.projectId;
}

export function pushAvailability(): PushAvailability {
  if (isRunningInExpoGo() || Platform.OS === 'web') return 'expoGo';
  if (!Device.isDevice) return 'simulator';
  if (!projectId()) return 'unconfigured';
  return 'available';
}

type NotificationsModule = typeof import('expo-notifications');

/** Carga perezosa: el módulo solo se evalúa fuera de Expo Go (ver cabecera). */
async function loadNotifications(): Promise<NotificationsModule> {
  // eslint-disable-next-line @typescript-eslint/no-require-imports -- carga perezosa deliberada
  return require('expo-notifications') as NotificationsModule;
}

export async function pushPermission(): Promise<PushPermission> {
  if (pushAvailability() !== 'available') return 'denied';
  const Notifications = await loadNotifications();
  const { status } = await Notifications.getPermissionsAsync();
  return status === 'granted' ? 'granted' : status === 'denied' ? 'denied' : 'undetermined';
}

/** Pide permiso (si hace falta) y registra el dispositivo. Devuelve si quedó activado. */
export async function enablePush(): Promise<boolean> {
  if (pushAvailability() !== 'available') return false;
  const Notifications = await loadNotifications();
  const current = await Notifications.getPermissionsAsync();
  const status =
    current.status === 'granted'
      ? current.status
      : (await Notifications.requestPermissionsAsync()).status;
  if (status !== 'granted') return false;
  await registerDevice();
  return true;
}

/** Al arrancar con sesión: si el permiso ya estaba concedido, renueva el registro. */
export async function syncPushRegistration(): Promise<void> {
  if ((await pushPermission()) === 'granted') await registerDevice();
}

/** Al cerrar sesión: este dispositivo deja de recibir avisos de la cuenta. */
export async function unregisterPush(): Promise<void> {
  if (registeredToken === null) return;
  const token = registeredToken;
  registeredToken = null;
  await unregisterPushToken(token);
}

async function registerDevice(): Promise<void> {
  const Notifications = await loadNotifications();
  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync(ANDROID_CHANNEL, {
      name: 'Avisos',
      importance: Notifications.AndroidImportance.DEFAULT,
    });
  }
  const { data: token } = await Notifications.getExpoPushTokenAsync({ projectId: projectId() });
  await registerPushToken(token, Platform.OS === 'ios' ? 'ios' : 'android');
  registeredToken = token;
}

/**
 * Escucha los toques en avisos (también el que abrió la app) y los avisos recibidos con la app
 * abierta. Devuelve la función para dejar de escuchar.
 */
export async function listenToNotifications(handlers: {
  onOpen: (url: unknown) => void;
  onReceive: () => void;
}): Promise<() => void> {
  if (pushAvailability() !== 'available') return () => undefined;
  const Notifications = await loadNotifications();
  Notifications.setNotificationHandler({
    handleNotification: async () => ({
      shouldShowBanner: true,
      shouldShowList: true,
      shouldPlaySound: false,
      shouldSetBadge: false,
    }),
  });
  const launch = Notifications.getLastNotificationResponse();
  if (launch && launch.notification.request.identifier !== handledLaunchId) {
    handledLaunchId = launch.notification.request.identifier;
    handlers.onOpen(launch.notification.request.content.data?.url);
  }
  const tap = Notifications.addNotificationResponseReceivedListener((response) =>
    handlers.onOpen(response.notification.request.content.data?.url),
  );
  const received = Notifications.addNotificationReceivedListener(() => handlers.onReceive());
  return () => {
    tap.remove();
    received.remove();
  };
}
