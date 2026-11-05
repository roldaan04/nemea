import { render, screen, userEvent } from '@testing-library/react-native';

import * as authService from '../authService';
import { AuthFailure } from '../authService';
import { usePendingRegistration } from '../pendingRegistration';
import { todayLocal } from '../policy';
import { useSessionStore } from '../sessionStore';
import { UNDERAGE_MESSAGE } from '../validation';
import { ForgotPasswordScreen } from './ForgotPasswordScreen';
import { ResetPasswordScreen } from './ResetPasswordScreen';
import { SignInScreen } from './SignInScreen';
import { SignUpScreen } from './SignUpScreen';
import { VerifyEmailScreen } from './VerifyEmailScreen';
import { WelcomeScreen } from './WelcomeScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn() };
let mockParams: Record<string, string> = {};

jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => mockParams,
}));
jest.mock('../authService', () => {
  const actual = jest.requireActual('../authService');
  return {
    ...actual,
    signUp: jest.fn(),
    signIn: jest.fn(),
    verifySignupCode: jest.fn(),
    resendSignupCode: jest.fn(),
    requestPasswordReset: jest.fn(),
    verifyRecoveryCode: jest.fn(),
    updatePassword: jest.fn(),
  };
});
jest.mock('../deviceFlags', () => ({
  hasSeenOnboarding: jest.fn(async () => false),
  markOnboardingSeen: jest.fn(async () => undefined),
}));

const service = jest.mocked(authService);

beforeEach(() => {
  jest.clearAllMocks();
  mockParams = {};
  usePendingRegistration.getState().clear();
  useSessionStore.setState({ status: 'signedOut', session: null, recovering: false });
});

async function fillSignUp(
  user: ReturnType<typeof userEvent.setup>,
  { year = '2000', acceptTerms = true } = {},
) {
  await user.type(screen.getByLabelText('Email'), 'Ana@Example.com');
  await user.type(screen.getByLabelText('Contraseña'), 'Contraseña123');
  await user.type(screen.getByLabelText('Día de nacimiento'), '5');
  await user.type(screen.getByLabelText('Mes de nacimiento'), '3');
  await user.type(screen.getByLabelText('Año de nacimiento'), year);
  if (acceptTerms) {
    await user.press(
      screen.getByRole('checkbox', { name: 'Acepto los Términos y la Política de privacidad' }),
    );
  }
}

describe('SignUpScreen', () => {
  it('ninguna casilla viene marcada (RGPD)', async () => {
    await render(<SignUpScreen />);

    for (const checkbox of screen.getAllByRole('checkbox')) {
      expect(checkbox).not.toBeChecked();
    }
  });

  it('exige aceptar los términos', async () => {
    const user = userEvent.setup();
    await render(<SignUpScreen />);
    await fillSignUp(user, { acceptTerms: false });

    await user.press(screen.getByRole('button', { name: 'Crear cuenta' }));

    expect(
      await screen.findByText('Tienes que aceptar los Términos y la Política de privacidad.'),
    ).toBeOnTheScreen();
    expect(service.signUp).not.toHaveBeenCalled();
  });

  it('bloquea a menores ANTES de crear la cuenta', async () => {
    const user = userEvent.setup();
    await render(<SignUpScreen />);
    await fillSignUp(user, { year: String(todayLocal().year - 13) });

    await user.press(screen.getByRole('button', { name: 'Crear cuenta' }));

    expect(await screen.findByText(UNDERAGE_MESSAGE)).toBeOnTheScreen();
    expect(service.signUp).not.toHaveBeenCalled();
  });

  it('registra, guarda en memoria los datos del perfil y pide el código', async () => {
    service.signUp.mockResolvedValue();
    const user = userEvent.setup();
    await render(<SignUpScreen />);
    await fillSignUp(user);

    await user.press(screen.getByRole('button', { name: 'Crear cuenta' }));

    expect(service.signUp).toHaveBeenCalledWith('ana@example.com', 'Contraseña123');
    expect(usePendingRegistration.getState().pending).toEqual({
      email: 'ana@example.com',
      birthDate: '2000-03-05',
      termsAccepted: true,
      marketingOptIn: false,
    });
    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/verify-email',
      params: { email: 'ana@example.com' },
    });
  });
});

describe('SignInScreen', () => {
  it('ante credenciales incorrectas muestra un error genérico', async () => {
    service.signIn.mockRejectedValue(new AuthFailure('invalid_credentials'));
    const user = userEvent.setup();
    await render(<SignInScreen />);

    await user.type(screen.getByLabelText('Email'), 'ana@example.com');
    await user.type(screen.getByLabelText('Contraseña'), 'mala');
    await user.press(screen.getByRole('button', { name: 'Entrar' }));

    expect(await screen.findByText('Email o contraseña incorrectos.')).toBeOnTheScreen();
  });

  it('con el email sin confirmar reenvía el código y lleva a verificarlo', async () => {
    service.signIn.mockRejectedValue(new AuthFailure('email_not_confirmed'));
    service.resendSignupCode.mockResolvedValue();
    const user = userEvent.setup();
    await render(<SignInScreen />);

    await user.type(screen.getByLabelText('Email'), 'ana@example.com');
    await user.type(screen.getByLabelText('Contraseña'), 'Contraseña123');
    await user.press(screen.getByRole('button', { name: 'Entrar' }));

    expect(service.resendSignupCode).toHaveBeenCalledWith('ana@example.com');
    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/verify-email',
      params: { email: 'ana@example.com' },
    });
  });
});

describe('VerifyEmailScreen', () => {
  it('verifica al completar los 6 dígitos', async () => {
    mockParams = { email: 'ana@example.com' };
    service.verifySignupCode.mockResolvedValue();
    const user = userEvent.setup();
    await render(<VerifyEmailScreen />);

    await user.type(screen.getByLabelText('Código de 6 dígitos'), '123456');

    expect(service.verifySignupCode).toHaveBeenCalledWith('ana@example.com', '123456');
  });

  it('un código incorrecto muestra el error y permite reintentar', async () => {
    mockParams = { email: 'ana@example.com' };
    service.verifySignupCode.mockRejectedValue(new AuthFailure('invalid_code'));
    const user = userEvent.setup();
    await render(<VerifyEmailScreen />);

    await user.type(screen.getByLabelText('Código de 6 dígitos'), '000000');

    expect(
      await screen.findByText('El código no es válido o ha caducado. Pide uno nuevo.'),
    ).toBeOnTheScreen();
  });

  it('no deja reenviar el código hasta que pasa la espera', async () => {
    mockParams = { email: 'ana@example.com' };
    await render(<VerifyEmailScreen />);

    expect(screen.getByRole('button', { name: /Reenviar código en \d+ s/ })).toBeDisabled();
  });

  it('sin email muestra cómo continuar', async () => {
    await render(<VerifyEmailScreen />);

    expect(screen.getByRole('header', { name: 'Falta tu email' })).toBeOnTheScreen();
  });
});

describe('ForgotPasswordScreen', () => {
  it('responde igual exista o no la cuenta y pasa a introducir el código', async () => {
    service.requestPasswordReset.mockResolvedValue();
    const user = userEvent.setup();
    await render(<ForgotPasswordScreen />);

    await user.type(screen.getByLabelText('Email'), 'nadie@example.com');
    await user.press(screen.getByRole('button', { name: 'Enviar código' }));

    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/reset-password',
      params: { email: 'nadie@example.com' },
    });
  });
});

describe('ResetPasswordScreen', () => {
  it('valida el código, guarda la contraseña y sale del modo recuperación', async () => {
    mockParams = { email: 'ana@example.com' };
    service.verifyRecoveryCode.mockResolvedValue();
    service.updatePassword.mockResolvedValue();
    const user = userEvent.setup();
    await render(<ResetPasswordScreen />);

    await user.type(screen.getByLabelText('Código de 6 dígitos'), '654321');
    await user.type(screen.getByLabelText('Contraseña nueva'), 'NuevaClave123');
    await user.type(screen.getByLabelText('Repite la contraseña'), 'NuevaClave123');
    await user.press(screen.getByRole('button', { name: 'Guardar contraseña' }));

    expect(service.verifyRecoveryCode).toHaveBeenCalledWith('ana@example.com', '654321');
    expect(service.updatePassword).toHaveBeenCalledWith('NuevaClave123');
    expect(useSessionStore.getState().recovering).toBe(false);
  });

  it('con el código ya verificado solo pide la contraseña', async () => {
    useSessionStore.setState({ recovering: true });
    await render(<ResetPasswordScreen />);

    expect(screen.queryByLabelText('Código de 6 dígitos')).not.toBeOnTheScreen();
    expect(screen.getByText('Código verificado. Elige tu contraseña nueva.')).toBeOnTheScreen();
  });

  it('avisa si las contraseñas no coinciden', async () => {
    useSessionStore.setState({ recovering: true });
    const user = userEvent.setup();
    await render(<ResetPasswordScreen />);

    await user.type(screen.getByLabelText('Contraseña nueva'), 'NuevaClave123');
    await user.type(screen.getByLabelText('Repite la contraseña'), 'OtraClave123');
    await user.press(screen.getByRole('button', { name: 'Guardar contraseña' }));

    expect(await screen.findByText('Las contraseñas no coinciden.')).toBeOnTheScreen();
    expect(service.updatePassword).not.toHaveBeenCalled();
  });
});

describe('WelcomeScreen', () => {
  it('recorre los 3 pasos y termina con crear cuenta o entrar', async () => {
    const user = userEvent.setup();
    await render(<WelcomeScreen />);

    expect(screen.getByText('Paso 1 de 3')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Siguiente' }));
    await user.press(screen.getByRole('button', { name: 'Siguiente' }));

    expect(screen.getByRole('header', { name: 'Aquí gana quien lo hace mejor' })).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Crear cuenta' }));
    expect(mockRouter.push).toHaveBeenCalledWith('/sign-up');
  });

  it('«Saltar» va al último paso', async () => {
    const user = userEvent.setup();
    await render(<WelcomeScreen />);

    await user.press(screen.getByRole('button', { name: 'Saltar' }));

    expect(screen.getByRole('button', { name: 'Ya tengo cuenta' })).toBeOnTheScreen();
  });
});
