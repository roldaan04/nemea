import * as fileSystem from 'expo-file-system';

import { requestVideoUpload } from './api';
import { contentTypeOf, uploadAttemptVideo, VideoUploadError } from './videoUpload';

jest.mock('./api', () => ({ requestVideoUpload: jest.fn() }));

const upload = (fileSystem as unknown as { __upload: jest.Mock }).__upload;
const ticket = {
  upload_url: 'https://x.supabase.co/storage/v1/object/upload/sign/attempt-videos/u/a.mov?token=t',
  method: 'PUT' as const,
  headers: { 'content-type': 'video/quicktime', 'x-upsert': 'true' },
  max_bytes: 52_428_800,
  expires_in_seconds: 7200,
};

beforeEach(() => {
  jest.mocked(requestVideoUpload).mockReset().mockResolvedValue(ticket);
  upload.mockReset().mockResolvedValue({ status: 200, body: '', headers: {} });
});

it.each([
  ['file:///cache/a.mov', 'video/quicktime'],
  ['file:///cache/a.MOV', 'video/quicktime'],
  ['file:///cache/a.mp4', 'video/mp4'],
])('%s → %s', (uri, type) => {
  expect(contentTypeOf(uri)).toBe(type);
});

it('pide la URL firmada y sube el archivo en bruto con PUT y las cabeceras de la API', async () => {
  const onProgress = jest.fn();
  upload.mockImplementation(async (_url, options) => {
    options.onProgress({ bytesSent: 50, totalBytes: 100 });
    return { status: 200, body: '', headers: {} };
  });

  const type = await uploadAttemptVideo({
    attemptId: 'a1',
    uri: 'file:///cache/a.mov',
    onProgress,
  });

  expect(type).toBe('video/quicktime');
  expect(requestVideoUpload).toHaveBeenCalledWith('a1', 'video/quicktime');
  expect(upload).toHaveBeenCalledWith(
    ticket.upload_url,
    expect.objectContaining({
      httpMethod: 'PUT',
      headers: ticket.headers,
    }),
  );
  expect(onProgress).toHaveBeenCalledWith({ sent: 50, total: 100 });
});

// Regresión: en iOS los bytes (Int64 nativo) llegan como BigInt y calcular el porcentaje rompía
// la pantalla con «Cannot convert 100 to BigInt».
it('entrega el progreso como number aunque la capa nativa envíe BigInt', async () => {
  const onProgress = jest.fn();
  upload.mockImplementation(async (_url, options) => {
    options.onProgress({ bytesSent: BigInt(50), totalBytes: BigInt(100) });
    return { status: 200, body: '', headers: {} };
  });

  await uploadAttemptVideo({ attemptId: 'a1', uri: 'file:///cache/a.mov', onProgress });

  expect(onProgress).toHaveBeenCalledWith({ sent: 50, total: 100 });
});

it('una respuesta de error de Storage es un fallo de subida', async () => {
  upload.mockResolvedValue({ status: 413, body: '', headers: {} });

  await expect(uploadAttemptVideo({ attemptId: 'a1', uri: 'file:///a.mp4' })).rejects.toEqual(
    new VideoUploadError(413),
  );
});

it('un fallo de red es un fallo de subida', async () => {
  upload.mockRejectedValue(new Error('offline'));

  await expect(
    uploadAttemptVideo({ attemptId: 'a1', uri: 'file:///a.mp4' }),
  ).rejects.toBeInstanceOf(VideoUploadError);
});
