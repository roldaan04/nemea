import { render, screen, userEvent } from '@testing-library/react-native';
import { Alert, type AlertButton } from 'react-native';

import { signOut } from '@/features/auth/authService';
import { usePendingRegistration } from '@/features/auth/pendingRegistration';
import { CURRENT_TERMS_VERSION } from '@/features/auth/policy';
import { ApiError } from '@/shared/api/errors';

import * as profileApi from '../api';
import type { Me } from '../api';
import { CreateProfileScreen } from './CreateProfileScreen';
import { EditProfileScreen } from './EditProfileScreen';
import { ProfileScreen } from './ProfileScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('@/features/auth/authService', () => ({ signOut: jest.fn(async () => undefined) }));
// La progresión se prueba en `features/wallet`; aquí solo importa que no bloquee el perfil.
jest.mock('@/features/wallet/components/ProgressionSection', () => ({
  ProgressionSection: () => null,
}));
// Los puntos del mes se prueban en `MySeasonSection.test.tsx`.
jest.mock('../components/MySeasonSection', () => ({ MySeasonSection: () => null }));
jest.mock('../api', () => ({
  useMe: jest.fn(),
  useCreateProfile: jest.fn(),
  useUpdateProfile: jest.fn(),
  useDeleteAccount: jest.fn(),
  useUsernameAvailability: jest.fn(() => ({ isFetching: false, data: undefined })),
}));

const api = jest.mocked(profileApi);

const ME: Me = {
  id: '11111111-1111-4111-8111-111111111111',
  email: 'ana@example.com',
  username: 'ana_garcia',
  display_name: 'Ana García',
  avatar_url: null,
  marketing_opt_in: false,
  terms_version: CURRENT_TERMS_VERSION,
  created_at: '2026-11-05T10:00:00Z',
  username_change_available_at: null,
};

function mutation(overrides: Record<string, unknown> = {}) {
  return { mutate: jest.fn(), isPending: false, error: null, ...overrides };
}

beforeEach(() => {
  jest.clearAllMocks();
  usePendingRegistration.getState().clear();
  api.useMe.mockReturnValue({ data: ME, isPending: false, isError: false } as never);
});

describe('CreateProfileScreen', () => {
  it('con los datos del registro en memoria, solo pide username y nombre visible', async () => {
    const create = mutation();
    api.useCreateProfile.mockReturnValue(create as never);
    usePendingRegistration.getState().setPending({
      email: 'ana@example.com',
      birthDate: '2000-03-05',
      termsAccepted: true,
      marketingOptIn: true,
    });
    const user = userEvent.setup();
    await render(<CreateProfileScreen />);

    expect(screen.queryByLabelText('Día de nacimiento')).not.toBeOnTheScreen();
    await user.type(screen.getByLabelText('Nombre de usuario'), 'Ana_Garcia');
    await user.type(screen.getByLabelText('Nombre visible'), ' Ana García ');
    await user.press(screen.getByRole('button', { name: 'Empezar' }));

    expect(create.mutate).toHaveBeenCalledWith(
      {
        username: 'ana_garcia',
        display_name: 'Ana García',
        birth_date: '2000-03-05',
        terms_version: CURRENT_TERMS_VERSION,
        terms_accepted: true,
        marketing_opt_in: true,
      },
      expect.any(Object),
    );
  });

  it('si se perdieron los datos del registro, vuelve a pedir fecha y términos', async () => {
    api.useCreateProfile.mockReturnValue(mutation() as never);
    await render(<CreateProfileScreen />);

    expect(screen.getByLabelText('Día de nacimiento')).toBeOnTheScreen();
    expect(
      screen.getByRole('checkbox', { name: 'Acepto los Términos y la Política de privacidad' }),
    ).not.toBeChecked();
  });

  it('muestra en el campo el error de username que devuelve la API', async () => {
    const error = new ApiError(409, { code: 'username_taken', message: 'Ese nombre está cogido.' });
    api.useCreateProfile.mockReturnValue(mutation({ error }) as never);
    await render(<CreateProfileScreen />);

    expect(screen.getByText('Ese nombre está cogido.')).toBeOnTheScreen();
  });
});

describe('ProfileScreen', () => {
  beforeEach(() => api.useDeleteAccount.mockReturnValue(mutation() as never));

  it('muestra nombre visible, username y email (nunca la fecha de nacimiento)', async () => {
    // Aunque una respuesta trajera la fecha por error, la pantalla no la pinta.
    api.useMe.mockReturnValue({
      data: { ...ME, birth_date: '2000-05-17' },
      isPending: false,
      isError: false,
    } as never);
    await render(<ProfileScreen />);

    expect(screen.getByText('Ana García')).toBeOnTheScreen();
    expect(screen.getByText('@ana_garcia')).toBeOnTheScreen();
    expect(screen.getByText('ana@example.com')).toBeOnTheScreen();
    expect(screen.queryByText(/2000|17\/05|17 de mayo/)).toBeNull();
  });

  it('cierra la sesión', async () => {
    const user = userEvent.setup();
    await render(<ProfileScreen />);

    await user.press(screen.getByRole('button', { name: 'Cerrar sesión' }));

    expect(signOut).toHaveBeenCalled();
  });

  it('eliminar la cuenta exige doble confirmación y luego cierra sesión', async () => {
    const deletion = mutation({
      mutate: jest.fn((_: unknown, options: { onSuccess: () => void }) => options.onSuccess()),
    });
    api.useDeleteAccount.mockReturnValue(deletion as never);
    const alert = jest.spyOn(Alert, 'alert').mockImplementation((_title, _msg, buttons) => {
      // Simula pulsar el botón destructivo de cada diálogo.
      (buttons as AlertButton[]).find((button) => button.style === 'destructive')?.onPress?.();
    });
    const user = userEvent.setup();
    await render(<ProfileScreen />);

    await user.press(screen.getByRole('button', { name: 'Eliminar cuenta' }));

    expect(alert).toHaveBeenCalledTimes(2);
    expect(deletion.mutate).toHaveBeenCalledTimes(1);
    expect(signOut).toHaveBeenCalled();
    alert.mockRestore();
  });

  it('error al cargar el perfil: permite reintentar', async () => {
    const refetch = jest.fn();
    api.useMe.mockReturnValue({
      isPending: false,
      isError: true,
      error: new ApiError(0, { code: 'network_error', message: 'No hay conexión.' }),
      refetch,
    } as never);
    const user = userEvent.setup();
    await render(<ProfileScreen />);

    await user.press(screen.getByRole('button', { name: 'Reintentar' }));

    expect(refetch).toHaveBeenCalled();
  });
});

describe('perfil ya cargado y refresco fallido', () => {
  // Regresión (auditoría I4): TanStack marca `isError` aunque conserve los datos.
  beforeEach(() => {
    api.useMe.mockReturnValue({
      data: ME,
      isPending: false,
      isError: true,
      error: new ApiError(0, { code: 'network_error', message: 'No hay conexión.' }),
      refetch: jest.fn(),
    } as never);
    api.useUpdateProfile.mockReturnValue(mutation() as never);
    api.useDeleteAccount.mockReturnValue(mutation() as never);
  });

  it('Perfil sigue mostrando los datos', async () => {
    await render(<ProfileScreen />);

    expect(screen.getByText('Ana García')).toBeOnTheScreen();
    expect(screen.queryByTestId('error-state')).toBeNull();
  });

  it('Editar perfil sigue mostrando el formulario', async () => {
    await render(<EditProfileScreen />);

    expect(screen.getByDisplayValue('Ana García')).toBeOnTheScreen();
    expect(screen.queryByTestId('error-state')).toBeNull();
  });
});

describe('EditProfileScreen', () => {
  it('solo envía los campos que han cambiado', async () => {
    const update = mutation();
    api.useUpdateProfile.mockReturnValue(update as never);
    const user = userEvent.setup();
    await render(<EditProfileScreen />);

    await user.clear(screen.getByLabelText('Nombre visible'));
    await user.type(screen.getByLabelText('Nombre visible'), 'Ana G.');
    await user.press(screen.getByRole('button', { name: 'Guardar cambios' }));

    expect(update.mutate).toHaveBeenCalledWith({ display_name: 'Ana G.' }, expect.any(Object));
  });

  it('con el username bloqueado indica desde cuándo podrá cambiarlo', async () => {
    api.useMe.mockReturnValue({
      data: { ...ME, username_change_available_at: '2026-12-05T10:00:00Z' },
      isPending: false,
      isError: false,
    } as never);
    api.useUpdateProfile.mockReturnValue(mutation() as never);
    await render(<EditProfileScreen />);

    expect(screen.getByLabelText('Nombre de usuario')).toHaveProp('editable', false);
    expect(
      screen.getByText('Podrás volver a cambiarlo a partir del 5 de diciembre.'),
    ).toBeOnTheScreen();
  });
});
