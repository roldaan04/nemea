import { act, render, screen, userEvent } from '@testing-library/react-native';
import * as cameraModule from 'expo-camera';
import { Alert } from 'react-native';

import { useChallenge } from '@/features/challenges/api';
import { challengeDetail } from '@/features/challenges/__fixtures__/challenges';
import { toApiError } from '@/shared/api/errors';

import { participation, participationInProgress } from '../__fixtures__/participations';
import { useAbandonAttempt, useParticipation, useStartRecording, useSubmitResult } from '../api';
import { useRecordings } from '../recordings';
import { uploadAttemptVideo } from '../videoUpload';
import { RecordAttemptScreen } from './RecordAttemptScreen';

const PARTICIPATION_ID = '20000000-0000-4000-8000-000000000001';
const ATTEMPT_ID = '10000000-0000-4000-8000-000000000009';
const mockRouter = { back: jest.fn(), replace: jest.fn(), canGoBack: jest.fn(() => true) };
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => ({ id: '20000000-0000-4000-8000-000000000001' }),
}));
jest.mock('../api', () => ({
  useParticipation: jest.fn(),
  useAbandonAttempt: jest.fn(),
  useSubmitResult: jest.fn(),
  useStartRecording: jest.fn(),
}));
jest.mock('@/features/challenges/api', () => ({ useChallenge: jest.fn() }));
jest.mock('../videoUpload', () => ({ uploadAttemptVideo: jest.fn() }));

const camera = (
  cameraModule as unknown as {
    __camera: {
      recordAsync: jest.Mock;
      stopRecording: jest.Mock;
      permission: { granted: boolean; canAskAgain: boolean };
      requestPermission: jest.Mock;
    };
  }
).__camera;
const submit = { mutateAsync: jest.fn() };
const abandon = { mutate: jest.fn() };
const startRecording = { mutateAsync: jest.fn() };

function given(data = participationInProgress()) {
  jest.mocked(useParticipation).mockReturnValue({
    isPending: false,
    isError: false,
    data,
    refetch: jest.fn(),
  } as never);
}

beforeEach(() => {
  jest.clearAllMocks();
  useRecordings.setState({ byAttempt: {} });
  camera.permission.granted = true;
  camera.permission.canAskAgain = true;
  jest.mocked(useSubmitResult).mockReturnValue(submit as never);
  jest.mocked(useAbandonAttempt).mockReturnValue(abandon as never);
  jest.mocked(useStartRecording).mockReturnValue(startRecording as never);
  startRecording.mutateAsync.mockResolvedValue(participationInProgress());
  jest.mocked(useChallenge).mockReturnValue({
    data: challengeDetail({
      metric: { kind: 'count', better: 'higher', unit_label: 'flexiones', time_limit_seconds: 60 },
    }),
  } as never);
  jest.mocked(uploadAttemptVideo).mockResolvedValue('video/quicktime');
  submit.mutateAsync.mockResolvedValue(participation());
  given();
});

async function recordVideo() {
  const user = userEvent.setup();
  await render(<RecordAttemptScreen />);
  await user.press(screen.getByRole('button', { name: 'Grabar' }));
  await act(async () => {
    await user.press(screen.getByRole('button', { name: 'Parar' }));
  });
  return user;
}

describe('RecordAttemptScreen', () => {
  it('graba sin audio con el tiempo fijo del reto más margen y un tope de tamaño', async () => {
    const user = userEvent.setup();
    await render(<RecordAttemptScreen />);

    expect(screen.getByTestId('camera-view').props.mute).toBe(true);
    await user.press(screen.getByRole('button', { name: 'Grabar' }));

    expect(startRecording.mutateAsync).toHaveBeenCalledWith(ATTEMPT_ID);
    expect(camera.recordAsync).toHaveBeenCalledWith({
      maxDuration: 70,
      maxFileSize: 48 * 1024 * 1024,
    });
    expect(screen.getByRole('button', { name: 'Parar' })).toBeOnTheScreen();
  });

  it('tras grabar pide el resultado y no permite volver a grabar el mismo intento', async () => {
    await recordVideo();

    expect(screen.getByRole('header', { name: '¿Cuál ha sido tu resultado?' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Grabar' })).not.toBeOnTheScreen();
    expect(useRecordings.getState().byAttempt[ATTEMPT_ID]?.uri).toBe('file:///cache/intento.mov');
  });

  it('sube el vídeo, registra el resultado y vuelve a la participación', async () => {
    const user = await recordVideo();

    await user.type(screen.getByLabelText('Número de triples'), '42');
    await user.press(screen.getByRole('button', { name: 'Enviar a validar' }));

    expect(uploadAttemptVideo).toHaveBeenCalledWith(
      expect.objectContaining({ attemptId: ATTEMPT_ID, uri: 'file:///cache/intento.mov' }),
    );
    expect(submit.mutateAsync).toHaveBeenCalledWith({
      attemptId: ATTEMPT_ID,
      value: 42,
      video: { content_type: 'video/quicktime', duration_ms: expect.any(Number) },
    });
    expect(useRecordings.getState().byAttempt[ATTEMPT_ID]).toBeUndefined();
    expect(mockRouter.back).toHaveBeenCalledTimes(1);
  });

  it('un resultado no válido se explica sin subir nada', async () => {
    const user = await recordVideo();

    await user.press(screen.getByRole('button', { name: 'Enviar a validar' }));

    expect(screen.getByText('Escribe tu resultado.')).toBeOnTheScreen();
    expect(uploadAttemptVideo).not.toHaveBeenCalled();
  });

  it('si falla la subida conserva la grabación y permite reintentar', async () => {
    jest.mocked(uploadAttemptVideo).mockRejectedValueOnce(new Error('offline'));
    const user = await recordVideo();
    await user.type(screen.getByLabelText('Número de triples'), '42');

    await user.press(screen.getByRole('button', { name: 'Enviar a validar' }));
    expect(screen.getByText(/No hemos podido subir el vídeo/)).toBeOnTheScreen();
    expect(useRecordings.getState().byAttempt[ATTEMPT_ID]).toBeDefined();

    await user.press(screen.getByRole('button', { name: 'Reintentar envío' }));
    expect(uploadAttemptVideo).toHaveBeenCalledTimes(2);
    expect(mockRouter.back).toHaveBeenCalledTimes(1);
  });

  it('muestra el mensaje de la API si rechaza el resultado', async () => {
    submit.mutateAsync.mockRejectedValueOnce(
      toApiError(409, {
        code: 'participation_closed',
        message: 'Este reto ya está cerrado: no admite más intentos ni resultados.',
        details: null,
      }),
    );
    const user = await recordVideo();
    await user.type(screen.getByLabelText('Número de triples'), '42');

    await user.press(screen.getByRole('button', { name: 'Enviar a validar' }));

    expect(screen.getByText(/Este reto ya está cerrado/)).toBeOnTheScreen();
  });

  it('si la API no marca la grabación, la cámara no graba y el intento sigue sin gastar', async () => {
    const user = userEvent.setup();
    startRecording.mutateAsync.mockRejectedValueOnce(new Error('offline'));
    await render(<RecordAttemptScreen />);

    await user.press(screen.getByRole('button', { name: 'Grabar' }));

    expect(camera.recordAsync).not.toHaveBeenCalled();
    expect(screen.getByText(/el intento sigue sin gastar/)).toBeOnTheScreen();
  });

  it('antes de grabar, salir no gasta el intento', async () => {
    const user = userEvent.setup();
    const alert = jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      buttons?.find((button) => button.text === 'Salir')?.onPress?.();
    });
    abandon.mutate.mockImplementation((_id, options) => options.onSuccess());
    await render(<RecordAttemptScreen />);

    expect(screen.getByTestId('before-recording-hint')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Salir sin grabar' }));

    expect(alert.mock.calls[0]?.[1]).toMatch(/no pierdes el intento/);
    expect(abandon.mutate).toHaveBeenCalledWith(ATTEMPT_ID, expect.anything());
    expect(mockRouter.back).toHaveBeenCalledTimes(1);
    alert.mockRestore();
  });

  it('ya grabando, abandonar pide confirmación y cuenta el intento como gastado', async () => {
    const user = userEvent.setup();
    const alert = jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      buttons?.find((button) => button.text === 'Abandonar')?.onPress?.();
    });
    abandon.mutate.mockImplementation((_id, options) => options.onSuccess());
    const started = participationInProgress();
    given({
      ...started,
      attempts: started.attempts.map((a) => ({
        ...a,
        recording_started_at: '2026-12-02T11:01:00Z',
      })),
    });
    await render(<RecordAttemptScreen />);

    expect(screen.queryByTestId('before-recording-hint')).toBeNull();
    await user.press(screen.getByRole('button', { name: 'Abandonar el intento' }));

    expect(alert.mock.calls[0]?.[1]).toMatch(/contará como intento gastado/);
    expect(abandon.mutate).toHaveBeenCalledWith(ATTEMPT_ID, expect.anything());
    expect(mockRouter.back).toHaveBeenCalledTimes(1);
    alert.mockRestore();
  });

  it('sin permiso de cámara lo pide explicando que no se graba audio', async () => {
    const user = userEvent.setup();
    camera.permission.granted = false;
    await render(<RecordAttemptScreen />);

    expect(screen.getByText(/No se graba audio/)).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Permitir cámara' }));

    expect(camera.requestPermission).toHaveBeenCalledTimes(1);
  });

  it('sin intento en curso lo explica y vuelve al reto', async () => {
    const user = userEvent.setup();
    given(participation({ id: PARTICIPATION_ID }));
    await render(<RecordAttemptScreen />);

    await user.press(screen.getByRole('button', { name: 'Volver a mi reto' }));

    expect(screen.getByRole('header', { name: 'No tienes un intento en curso' })).toBeOnTheScreen();
    expect(mockRouter.back).toHaveBeenCalledTimes(1);
  });
});
