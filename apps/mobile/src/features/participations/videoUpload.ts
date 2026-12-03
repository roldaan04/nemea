import { File } from 'expo-file-system';

import { requestVideoUpload } from './api';
import type { VideoContentType } from './types';

/**
 * Tipo del vídeo grabado según su extensión: iOS graba `.mov` (QuickTime) y Android `.mp4`.
 * La API solo acepta estos dos (ADR 0005).
 */
export function contentTypeOf(uri: string): VideoContentType {
  return uri.toLowerCase().endsWith('.mov') ? 'video/quicktime' : 'video/mp4';
}

export class VideoUploadError extends Error {
  constructor(readonly status: number | null) {
    super(status === null ? 'Fallo de red al subir el vídeo' : `Storage respondió ${status}`);
    this.name = 'VideoUploadError';
  }
}

export type UploadProgress = { sent: number; total: number };

/**
 * Sube el vídeo del intento directamente a Storage (bucket privado), sin pasar por la API:
 * 1) la API firma una URL para la ruta del intento; 2) `PUT` nativo del archivo en bruto con
 * progreso. Se puede repetir: la API firma otra URL y la ruta se sobrescribe.
 */
export async function uploadAttemptVideo({
  attemptId,
  uri,
  onProgress,
}: {
  attemptId: string;
  uri: string;
  onProgress?: (progress: UploadProgress) => void;
}): Promise<VideoContentType> {
  const contentType = contentTypeOf(uri);
  const ticket = await requestVideoUpload(attemptId, contentType);
  let result;
  try {
    result = await new File(uri).upload(ticket.upload_url, {
      httpMethod: ticket.method,
      headers: ticket.headers,
      // En iOS los bytes llegan como BigInt (Int64 nativo) aunque el tipo diga `number`.
      onProgress: ({ bytesSent, totalBytes }) =>
        onProgress?.({ sent: Number(bytesSent), total: Number(totalBytes) }),
    });
  } catch {
    throw new VideoUploadError(null);
  }
  if (result.status < 200 || result.status >= 300) throw new VideoUploadError(result.status);
  return contentType;
}
