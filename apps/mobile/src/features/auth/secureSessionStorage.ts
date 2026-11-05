import * as SecureStore from 'expo-secure-store';

/**
 * Almacenamiento de la sesión de Supabase en expo-secure-store (Keychain / Keystore).
 *
 * SecureStore admite unos 2048 bytes por valor y una sesión los supera, así que el valor se
 * trocea en varias entradas. Toda la sesión queda en el almacén seguro del sistema, sin copias
 * en AsyncStorage (la alternativa de la guía de Supabase cifra con aes-js, sin mantenimiento).
 */

// Trozos de 500 puntos de código: como mucho 2000 bytes en UTF-8 (4 bytes por carácter).
const CHUNK_CODE_POINTS = 500;

const OPTIONS: SecureStore.SecureStoreOptions = {
  // Disponible tras el primer desbloqueo (refresco del token en segundo plano) y sin
  // migrar a otros dispositivos por copias de seguridad.
  keychainAccessible: SecureStore.AFTER_FIRST_UNLOCK_THIS_DEVICE_ONLY,
};

const countKey = (key: string) => `${key}.count`;
const chunkKey = (key: string, index: number) => `${key}.${index}`;

function splitIntoChunks(value: string): string[] {
  const codePoints = Array.from(value);
  const chunks: string[] = [];
  for (let start = 0; start < codePoints.length; start += CHUNK_CODE_POINTS) {
    chunks.push(codePoints.slice(start, start + CHUNK_CODE_POINTS).join(''));
  }
  return chunks.length > 0 ? chunks : [''];
}

async function readCount(key: string): Promise<number> {
  const raw = await SecureStore.getItemAsync(countKey(key), OPTIONS);
  const count = raw === null ? 0 : Number.parseInt(raw, 10);
  return Number.isInteger(count) && count > 0 ? count : 0;
}

async function deleteChunks(key: string, from: number, to: number): Promise<void> {
  for (let index = from; index < to; index += 1) {
    await SecureStore.deleteItemAsync(chunkKey(key, index), OPTIONS);
  }
}

function warn(operation: string, error: unknown): void {
  // Sin datos de la sesión: solo la operación y el tipo de error.
  console.warn(`[auth] SecureStore ${operation} falló; se continúa sin sesión persistida.`, {
    error: error instanceof Error ? error.name : typeof error,
  });
}

async function readSession(key: string): Promise<string | null> {
  const count = await readCount(key);
  if (count === 0) return null;
  const chunks: string[] = [];
  for (let index = 0; index < count; index += 1) {
    const chunk = await SecureStore.getItemAsync(chunkKey(key, index), OPTIONS);
    if (chunk === null) {
      // Escritura interrumpida: mejor sin sesión (volver a entrar) que con una corrupta.
      await removeSession(key);
      return null;
    }
    chunks.push(chunk);
  }
  return chunks.join('');
}

async function writeSession(key: string, value: string): Promise<void> {
  const previousCount = await readCount(key);
  const chunks = splitIntoChunks(value);
  for (const [index, chunk] of chunks.entries()) {
    await SecureStore.setItemAsync(chunkKey(key, index), chunk, OPTIONS);
  }
  await SecureStore.setItemAsync(countKey(key), String(chunks.length), OPTIONS);
  await deleteChunks(key, chunks.length, previousCount);
}

async function removeSession(key: string): Promise<void> {
  const count = await readCount(key);
  await deleteChunks(key, 0, count);
  await SecureStore.deleteItemAsync(countKey(key), OPTIONS);
}

/**
 * Adaptador para supabase-js. Tolerante a fallos del almacén seguro (dispositivo bloqueado,
 * llavero corrupto, plataforma sin SecureStore): si leer falla se trata como «sin sesión» y
 * si guardar falla la sesión sigue en memoria. Así la app nunca se queda bloqueada en el
 * splash esperando una sesión que no puede leer.
 */
export const secureSessionStorage = {
  async getItem(key: string): Promise<string | null> {
    try {
      return await readSession(key);
    } catch (error) {
      warn('getItem', error);
      return null;
    }
  },
  async setItem(key: string, value: string): Promise<void> {
    try {
      await writeSession(key, value);
    } catch (error) {
      warn('setItem', error);
    }
  },
  async removeItem(key: string): Promise<void> {
    try {
      await removeSession(key);
    } catch (error) {
      warn('removeItem', error);
    }
  },
};
