import {
  API_TIMEOUT_MS,
  apiRequest,
  configureApiAuth,
  createApiClient,
  type ApiAuth,
} from './client';
import { ApiError, NETWORK_ERROR_CODE } from './errors';
import { shouldRetry } from './queryClient';

function response(status: number, body?: unknown): Response {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function result<T>(status: number, data?: T, error?: unknown) {
  return { data, error, response: response(status, data ?? error) };
}

function authStub(overrides: Partial<ApiAuth> = {}): ApiAuth & Record<string, jest.Mock> {
  return {
    getAccessToken: jest.fn(async () => 'token-1'),
    refreshSession: jest.fn(async () => true),
    onSessionExpired: jest.fn(async () => undefined),
    ...overrides,
  } as ApiAuth & Record<string, jest.Mock>;
}

describe('apiRequest', () => {
  it('devuelve los datos de una respuesta correcta', async () => {
    configureApiAuth(authStub());

    await expect(apiRequest(async () => result(200, { ok: 1 }))).resolves.toEqual({ ok: 1 });
  });

  it('convierte el contrato de error en ApiError con el mensaje de la API', async () => {
    configureApiAuth(authStub());
    const body = { code: 'username_taken', message: 'Ese nombre está cogido.', details: null };

    const error = await apiRequest(async () => result(409, undefined, body)).catch((e) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 409, code: 'username_taken', isClientError: true });
    expect(error.message).toBe('Ese nombre está cogido.');
  });

  it('un fallo de red se traduce en network_error', async () => {
    configureApiAuth(authStub());

    const error = await apiRequest(async () => {
      throw new TypeError('Network request failed');
    }).catch((e) => e);

    expect(error).toMatchObject({ status: 0, code: NETWORK_ERROR_CODE });
  });

  it('ante un 401 renueva la sesión y reintenta una vez', async () => {
    const auth = authStub();
    configureApiAuth(auth);
    const call = jest
      .fn()
      .mockResolvedValueOnce(result(401, undefined, { code: 'token_expired', message: 'x' }))
      .mockResolvedValueOnce(result(200, { id: 'me' }));

    await expect(apiRequest(call)).resolves.toEqual({ id: 'me' });
    expect(auth.refreshSession).toHaveBeenCalledTimes(1);
    expect(call).toHaveBeenCalledTimes(2);
    expect(auth.onSessionExpired).not.toHaveBeenCalled();
  });

  it('si el 401 persiste, cierra la sesión', async () => {
    const auth = authStub({ refreshSession: jest.fn(async () => false) });
    configureApiAuth(auth);

    const error = await apiRequest(async () =>
      result(401, undefined, { code: 'invalid_token', message: 'x' }),
    ).catch((e) => e);

    expect(error).toMatchObject({ status: 401 });
    expect(auth.onSessionExpired).toHaveBeenCalledTimes(1);
  });
});

describe('createApiClient', () => {
  const realFetch = global.fetch;
  afterEach(() => {
    global.fetch = realFetch;
  });

  it('añade el token de la sesión como Bearer', async () => {
    configureApiAuth(authStub({ getAccessToken: jest.fn(async () => 'abc.def.ghi') }));
    const fetchMock = jest.fn(async (_request: Request) =>
      response(200, { status: 'ok', version: '0.1.0' }),
    );
    global.fetch = fetchMock as unknown as typeof fetch;

    await createApiClient('http://api.test').GET('/health');

    const request = fetchMock.mock.calls[0]?.[0] as Request;
    expect(request.url).toBe('http://api.test/health');
    expect(request.headers.get('Authorization')).toBe('Bearer abc.def.ghi');
  });
});

describe('timeout del cliente HTTP', () => {
  const realFetch = global.fetch;
  afterEach(() => {
    global.fetch = realFetch;
  });

  it('una petición que no responde se corta y se trata como fallo de red', async () => {
    // Regresión (auditoría I4): sin timeout, el splash podía quedarse colgado indefinidamente.
    configureApiAuth(authStub());
    global.fetch = jest.fn(
      (_input: RequestInfo | URL, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => reject(new Error('aborted')));
        }),
    ) as unknown as typeof fetch;
    const client = createApiClient('http://api.test', { timeoutMs: 20 });

    await expect(apiRequest(() => client.GET('/health'))).rejects.toMatchObject({
      code: NETWORK_ERROR_CODE,
      status: 0,
    });
  });

  it('el valor por defecto es razonable para una red móvil', () => {
    expect(API_TIMEOUT_MS).toBeGreaterThanOrEqual(10_000);
    expect(API_TIMEOUT_MS).toBeLessThanOrEqual(30_000);
  });
});

describe('shouldRetry', () => {
  const clientError = new ApiError(404, { code: 'not_found', message: 'x' });
  const serverError = new ApiError(503, { code: 'auth_unavailable', message: 'x' });

  it('no reintenta errores 4xx', () => {
    expect(shouldRetry(0, clientError)).toBe(false);
  });

  it('reintenta fallos transitorios hasta 2 veces', () => {
    expect(shouldRetry(0, serverError)).toBe(true);
    expect(shouldRetry(1, serverError)).toBe(true);
    expect(shouldRetry(2, serverError)).toBe(false);
  });
});
