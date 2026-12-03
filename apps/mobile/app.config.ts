// Hook recomendado por Expo para poder importar brand.ts y tokens.ts (TypeScript) desde aquí.
import 'tsx/cjs';

import type { ConfigContext, ExpoConfig } from 'expo/config';

import { ANDROID_PACKAGE, APP_NAME, APP_SCHEME, APP_SLUG, IOS_BUNDLE_ID } from './src/shared/brand';
import { palette } from './src/shared/theme/tokens';

const BRAND_ASSETS = './assets/brand';

/**
 * Configuración de Expo. Nombre, identificadores y colores salen de `brand.ts` y `tokens.ts`
 * para que un cambio de marca o de paleta no requiera tocar este archivo.
 */
export default ({ config }: ConfigContext): ExpoConfig => ({
  ...config,
  name: APP_NAME,
  slug: APP_SLUG,
  scheme: APP_SCHEME,
  version: '0.1.0',
  orientation: 'portrait',
  // v1 solo modo oscuro (decisiones-pendientes #21, decidido).
  userInterfaceStyle: 'dark',
  backgroundColor: palette.bg,
  icon: `${BRAND_ASSETS}/icon/app-icon-1024.png`,
  ios: {
    bundleIdentifier: IOS_BUNDLE_ID,
    supportsTablet: false,
  },
  android: {
    package: ANDROID_PACKAGE,
    adaptiveIcon: {
      foregroundImage: `${BRAND_ASSETS}/icon/adaptive-foreground-1024.png`,
      monochromeImage: `${BRAND_ASSETS}/icon/adaptive-monochrome-1024.png`,
      backgroundColor: palette.bg,
    },
    predictiveBackGestureEnabled: false,
  },
  web: {
    favicon: `${BRAND_ASSETS}/icon/favicon-48.png`,
  },
  plugins: [
    'expo-router',
    ['expo-status-bar', { style: 'light' }],
    'expo-font',
    'expo-secure-store',
    // Fase 7: compartir resultados (imagen) y avisos push (solo en builds de desarrollo o tienda).
    'expo-sharing',
    [
      'expo-notifications',
      {
        icon: `${BRAND_ASSETS}/icon/adaptive-monochrome-1024.png`,
        color: palette.primary,
      },
    ],
    [
      // Fase 4: los intentos se graban SIN audio (no se pide micrófono; mejor para la privacidad).
      'expo-camera',
      {
        cameraPermission: `${APP_NAME} usa la cámara para grabar tus intentos y poder validarlos.`,
        microphonePermission: false,
        recordAudioAndroid: false,
      },
    ],
    [
      // Splash nativo: solo isotipo sobre `bg` (Android 12+ solo admite un icono centrado).
      'expo-splash-screen',
      {
        image: `${BRAND_ASSETS}/splash/splash-icon-1024.png`,
        imageWidth: 200,
        resizeMode: 'contain',
        backgroundColor: palette.bg,
      },
    ],
  ],
  experiments: {
    typedRoutes: true,
  },
  // Push (Fase 7): `getExpoPushTokenAsync` necesita el id del proyecto de EAS. No es secreto; se
  // pasa por entorno (`EAS_PROJECT_ID`) para no fijarlo antes de crear el proyecto (`eas init`).
  extra: {
    ...config.extra,
    ...(process.env.EAS_PROJECT_ID ? { eas: { projectId: process.env.EAS_PROJECT_ID } } : {}),
  },
});
