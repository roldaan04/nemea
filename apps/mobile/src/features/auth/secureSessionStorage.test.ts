import * as SecureStore from 'expo-secure-store';

import { secureSessionStorage } from './secureSessionStorage';

jest.mock('expo-secure-store', () => {
  const store = new Map<string, string>();
  return {
    AFTER_FIRST_UNLOCK_THIS_DEVICE_ONLY: 'afterFirstUnlockThisDevice',
    __store: store,
    getItemAsync: jest.fn(async (key: string) => store.get(key) ?? null),
    setItemAsync: jest.fn(async (key: string, value: string) => {
      // SecureStore puede fallar con valores grandes: el adaptador nunca debe superarlo.
      if (new TextEncoder().encode(value).length > 2048) throw new Error('value too large');
      store.set(key, value);
    }),
    deleteItemAsync: jest.fn(async (key: string) => {
      store.delete(key);
    }),
  };
});

const backing = (SecureStore as unknown as { __store: Map<string, string> }).__store;
const KEY = 'sb-abc-auth-token';

describe('secureSessionStorage', () => {
  beforeEach(() => backing.clear());

  it('guarda y recupera un valor grande troceándolo bajo el límite de SecureStore', async () => {
    const session = JSON.stringify({ access_token: 'x'.repeat(5000), user: { name: 'Ñandú 🏀' } });

    await secureSessionStorage.setItem(KEY, session);

    expect(await secureSessionStorage.getItem(KEY)).toBe(session);
    expect(backing.get(`${KEY}.count`)).toBe('11');
  });

  it('no parte caracteres fuera del plano básico (emojis) entre trozos', async () => {
    const value = '🏀'.repeat(1200);

    await secureSessionStorage.setItem(KEY, value);

    expect(await secureSessionStorage.getItem(KEY)).toBe(value);
  });

  it('borra los trozos sobrantes al guardar un valor más corto', async () => {
    await secureSessionStorage.setItem(KEY, 'a'.repeat(1600));
    await secureSessionStorage.setItem(KEY, 'corto');

    expect(await secureSessionStorage.getItem(KEY)).toBe('corto');
    expect([...backing.keys()].sort()).toEqual([`${KEY}.0`, `${KEY}.count`]);
  });

  it('devuelve null y limpia si falta un trozo (escritura interrumpida)', async () => {
    await secureSessionStorage.setItem(KEY, 'b'.repeat(1200));
    backing.delete(`${KEY}.1`);

    expect(await secureSessionStorage.getItem(KEY)).toBeNull();
    expect(backing.size).toBe(0);
  });

  it('removeItem elimina todas las entradas', async () => {
    await secureSessionStorage.setItem(KEY, 'c'.repeat(1200));

    await secureSessionStorage.removeItem(KEY);

    expect(backing.size).toBe(0);
    expect(await secureSessionStorage.getItem(KEY)).toBeNull();
  });

  it('si el almacén seguro falla al leer, se trata como «sin sesión» (no bloquea el arranque)', async () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    jest.mocked(SecureStore.getItemAsync).mockRejectedValueOnce(new Error('keychain locked'));

    await expect(secureSessionStorage.getItem(KEY)).resolves.toBeNull();
    expect(warn).toHaveBeenCalled();
    warn.mockRestore();
  });

  it('si falla al guardar, no rompe el inicio de sesión (la sesión sigue en memoria)', async () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    jest.mocked(SecureStore.setItemAsync).mockRejectedValueOnce(new Error('disk full'));

    await expect(secureSessionStorage.setItem(KEY, 'valor')).resolves.toBeUndefined();
    warn.mockRestore();
  });
});
