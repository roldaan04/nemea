import { ApiError } from '@/shared/api/errors';

import { resolveGate, type GateInput } from './appGate';

const notFound = new ApiError(404, { code: 'profile_not_found', message: 'x' });
const offline = new ApiError(0, { code: 'network_error', message: 'x' });

const base: GateInput = {
  authStatus: 'signedIn',
  recovering: false,
  meStatus: 'success',
  meError: null,
};

describe('resolveGate', () => {
  it.each<[string, Partial<GateInput>, ReturnType<typeof resolveGate>]>([
    ['restaurando la sesión', { authStatus: 'loading' }, 'loading'],
    ['sin sesión', { authStatus: 'signedOut' }, 'signedOut'],
    ['recuperando contraseña con sesión temporal', { recovering: true }, 'signedOut'],
    ['comprobando el perfil', { meStatus: 'pending' }, 'loading'],
    ['sin perfil todavía', { meStatus: 'error', meError: notFound }, 'needsProfile'],
    ['error al cargar el perfil', { meStatus: 'error', meError: offline }, 'error'],
    ['con perfil', {}, 'ready'],
  ])('%s', (_case, overrides, expected) => {
    expect(resolveGate({ ...base, ...overrides })).toBe(expected);
  });
});
