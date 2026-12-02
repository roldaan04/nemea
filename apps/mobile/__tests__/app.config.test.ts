/// <reference types="node" />
import { existsSync } from 'node:fs';
import { join } from 'node:path';

import type { ExpoConfig } from 'expo/config';

import appConfig from '../app.config';
import { ANDROID_PACKAGE, APP_NAME, APP_SCHEME, IOS_BUNDLE_ID } from '../src/shared/brand';
import { palette } from '../src/shared/theme/tokens';

// El hook de tsx solo hace falta cuando Expo carga el config en Node; Jest ya transpila TS.
jest.mock('tsx/cjs', () => ({}));

const config: ExpoConfig = appConfig({ config: {} } as Parameters<typeof appConfig>[0]);
const projectRoot = join(__dirname, '..');

function splashOptions(): Record<string, unknown> {
  const entry = config.plugins?.find(
    (plugin): plugin is [string, Record<string, unknown>] =>
      Array.isArray(plugin) && plugin[0] === 'expo-splash-screen',
  );
  if (!entry) throw new Error('Falta el plugin expo-splash-screen');
  return entry[1];
}

describe('app.config', () => {
  it('toma nombre e identificadores de brand.ts', () => {
    expect(config.name).toBe(APP_NAME);
    expect(config.scheme).toBe(APP_SCHEME);
    expect(config.ios?.bundleIdentifier).toBe(IOS_BUNDLE_ID);
    expect(config.android?.package).toBe(ANDROID_PACKAGE);
  });

  it('fija el tema oscuro y los colores de fondo desde los tokens', () => {
    expect(config.userInterfaceStyle).toBe('dark');
    expect(config.backgroundColor).toBe(palette.bg);
    expect(config.android?.adaptiveIcon?.backgroundColor).toBe(palette.bg);
    expect(splashOptions().backgroundColor).toBe(palette.bg);
  });

  it('apunta a assets de marca que existen en disco', () => {
    const paths = [
      config.icon,
      config.android?.adaptiveIcon?.foregroundImage,
      config.android?.adaptiveIcon?.monochromeImage,
      config.web?.favicon,
      splashOptions().image,
    ];
    for (const path of paths) {
      expect(typeof path).toBe('string');
      expect(existsSync(join(projectRoot, path as string))).toBe(true);
    }
  });
});

describe('permisos de cámara (Fase 4)', () => {
  it('pide cámara con un texto claro y nunca el micrófono', () => {
    const entry = config.plugins?.find(
      (plugin) => Array.isArray(plugin) && plugin[0] === 'expo-camera',
    ) as [string, Record<string, unknown>] | undefined;

    expect(entry?.[1].cameraPermission).toMatch(/grabar tus intentos/);
    expect(entry?.[1].microphonePermission).toBe(false);
    expect(entry?.[1].recordAudioAndroid).toBe(false);
  });
});
