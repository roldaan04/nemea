import { fireEvent, render, screen } from '@testing-library/react-native';

import { ApiError } from '@/shared/api/errors';

import { useNotificationPreferences, useUpdateNotificationPreferences } from '../api';
import { NotificationSettingsScreen } from './NotificationSettingsScreen';

jest.mock('expo-router', () => ({
  useRouter: () => ({ back: jest.fn(), canGoBack: () => true, replace: jest.fn() }),
}));
jest.mock('../api', () => ({
  useNotificationPreferences: jest.fn(),
  useUpdateNotificationPreferences: jest.fn(),
}));

const ALL_ON = {
  social: true,
  validations: true,
  reminders: true,
  ranking: true,
  achievements: true,
  quiet_hours: true,
};
const mutate = jest.fn();

beforeEach(() => {
  mutate.mockReset();
  jest.mocked(useUpdateNotificationPreferences).mockReturnValue({
    mutate,
    isError: false,
  } as never);
});

describe('NotificationSettingsScreen', () => {
  it('muestra un interruptor por categoría y las horas de silencio', async () => {
    jest.mocked(useNotificationPreferences).mockReturnValue({
      data: { ...ALL_ON, ranking: false },
      isPending: false,
    } as never);
    await render(<NotificationSettingsScreen />);

    for (const title of [
      'Validaciones',
      'Ranking',
      'Recordatorio de Liga',
      'Logros',
      'Amigos y grupos',
      'Horas de silencio',
    ]) {
      expect(screen.getByRole('switch', { name: title })).toBeOnTheScreen();
    }
    expect(screen.getByRole('switch', { name: 'Ranking' })).toHaveProp('value', false);
    expect(screen.getByText(/En Amigos › Actividad los verás todos/)).toBeOnTheScreen();
  });

  it('guarda las preferencias completas al cambiar una', async () => {
    jest.mocked(useNotificationPreferences).mockReturnValue({
      data: ALL_ON,
      isPending: false,
    } as never);
    await render(<NotificationSettingsScreen />);

    fireEvent(screen.getByRole('switch', { name: 'Horas de silencio' }), 'valueChange', false);

    expect(mutate).toHaveBeenCalledWith({ ...ALL_ON, quiet_hours: false });
  });

  it('avisa si no se pudo guardar', async () => {
    jest.mocked(useNotificationPreferences).mockReturnValue({
      data: ALL_ON,
      isPending: false,
    } as never);
    jest.mocked(useUpdateNotificationPreferences).mockReturnValue({
      mutate,
      isError: true,
    } as never);
    await render(<NotificationSettingsScreen />);

    expect(
      screen.getByText('No hemos podido guardar el cambio. Inténtalo de nuevo.'),
    ).toBeOnTheScreen();
  });

  it('carga y error con reintento', async () => {
    jest.mocked(useNotificationPreferences).mockReturnValue({ isPending: true } as never);
    const { rerender } = await render(<NotificationSettingsScreen />);
    expect(screen.getByLabelText('Cargando tus avisos')).toBeOnTheScreen();

    const refetch = jest.fn();
    jest.mocked(useNotificationPreferences).mockReturnValue({
      isPending: false,
      isError: true,
      error: new ApiError(0, { code: 'network_error', message: 'x' }),
      data: undefined,
      refetch,
    } as never);
    await rerender(<NotificationSettingsScreen />);
    expect(screen.getByTestId('error-state')).toBeOnTheScreen();
  });
});
