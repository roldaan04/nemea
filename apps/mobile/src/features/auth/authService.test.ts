import { AuthApiError, AuthRetryableFetchError } from '@supabase/supabase-js';

import {
  AuthFailure,
  handleAuthCallback,
  requestPasswordReset,
  signIn,
  signUp,
  verifySignupCode,
} from './authService';
import { getSupabase } from './supabase';

jest.mock('./supabase', () => ({ getSupabase: jest.fn() }));
jest.mock('expo-linking', () => ({
  createURL: (path: string) => `nemea://${path}`,
  parse: (url: string) => {
    const query = url.split('?')[1] ?? '';
    return { queryParams: Object.fromEntries(new URLSearchParams(query)) };
  },
}));

const auth = {
  signUp: jest.fn(),
  verifyOtp: jest.fn(),
  signInWithPassword: jest.fn(),
  resetPasswordForEmail: jest.fn(),
};
jest.mocked(getSupabase).mockReturnValue({ auth } as unknown as ReturnType<typeof getSupabase>);

const apiError = (code: string, status = 400) => new AuthApiError('server says no', status, code);

async function failureCode(promise: Promise<unknown>): Promise<string> {
  const error = await promise.catch((e: unknown) => e);
  expect(error).toBeInstanceOf(AuthFailure);
  return (error as AuthFailure).code;
}

describe('authService', () => {
  beforeEach(() => jest.clearAllMocks());

  it('signUp envía el enlace de respaldo con el scheme de la app', async () => {
    auth.signUp.mockResolvedValue({ data: { user: null, session: null }, error: null });

    await signUp('ana@example.com', 'Contraseña123');

    expect(auth.signUp).toHaveBeenCalledWith({
      email: 'ana@example.com',
      password: 'Contraseña123',
      options: { emailRedirectTo: 'nemea://auth/callback' },
    });
  });

  it.each([
    ['invalid_credentials', 'invalid_credentials'],
    ['email_not_confirmed', 'email_not_confirmed'],
    ['over_request_rate_limit', 'rate_limited'],
    ['something_new', 'unknown'],
  ])('traduce el error de login %s → %s', async (supabaseCode, expected) => {
    auth.signInWithPassword.mockResolvedValue({ data: {}, error: apiError(supabaseCode) });

    expect(await failureCode(signIn('a@b.co', 'x'))).toBe(expected);
  });

  it('un código caducado o incorrecto es invalid_code', async () => {
    auth.verifyOtp.mockResolvedValue({ data: {}, error: apiError('otp_expired', 403) });

    expect(await failureCode(verifySignupCode('a@b.co', '123456'))).toBe('invalid_code');
    expect(auth.verifyOtp).toHaveBeenCalledWith({
      email: 'a@b.co',
      token: '123456',
      type: 'signup',
    });
  });

  it('los fallos de red se distinguen para mostrar el estado offline', async () => {
    auth.signInWithPassword.mockResolvedValue({
      data: {},
      error: new AuthRetryableFetchError('Failed to fetch', 0),
    });

    expect(await failureCode(signIn('a@b.co', 'x'))).toBe('network');
  });

  it('la recuperación no revela si el email existe', async () => {
    auth.resetPasswordForEmail.mockResolvedValue({ data: {}, error: apiError('user_not_found') });

    await expect(requestPasswordReset('nadie@example.com')).resolves.toBeUndefined();
  });

  it('la recuperación sí propaga los límites de envío', async () => {
    auth.resetPasswordForEmail.mockResolvedValue({
      data: {},
      error: apiError('over_email_send_rate_limit', 429),
    });

    expect(await failureCode(requestPasswordReset('a@b.co'))).toBe('rate_limited');
  });

  it('el enlace de respaldo verifica el token_hash', async () => {
    auth.verifyOtp.mockResolvedValue({ data: {}, error: null });

    const type = await handleAuthCallback('nemea://auth/callback?token_hash=abc&type=signup');

    expect(type).toBe('signup');
    expect(auth.verifyOtp).toHaveBeenCalledWith({ token_hash: 'abc', type: 'signup' });
  });

  it('rechaza enlaces sin token o con tipo desconocido', async () => {
    expect(await failureCode(handleAuthCallback('nemea://auth/callback?type=signup'))).toBe(
      'invalid_code',
    );
    expect(
      await failureCode(handleAuthCallback('nemea://auth/callback?token_hash=x&type=magic')),
    ).toBe('invalid_code');
  });
});
