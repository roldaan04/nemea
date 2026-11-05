/** Contrato de error de la API: `{code, message, details}` (ver apps/api/README.md). */
export type ApiErrorBody = {
  code: string;
  message: string;
  details?: unknown;
};

export const NETWORK_ERROR_CODE = 'network_error';

/**
 * Error de una llamada a la API. `status` 0 = sin respuesta (red caída, timeout).
 * `message` ya viene en español desde la API y puede mostrarse al usuario.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: unknown;

  constructor(status: number, body: ApiErrorBody) {
    super(body.message);
    this.name = 'ApiError';
    this.status = status;
    this.code = body.code;
    this.details = body.details;
  }

  /** Errores del cliente (4xx): reintentar no sirve. */
  get isClientError(): boolean {
    return this.status >= 400 && this.status < 500;
  }
}

export function isApiError(error: unknown, code?: string): error is ApiError {
  return error instanceof ApiError && (code === undefined || error.code === code);
}

function isErrorBody(value: unknown): value is ApiErrorBody {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as ApiErrorBody).code === 'string' &&
    typeof (value as ApiErrorBody).message === 'string'
  );
}

/** Convierte una respuesta de error en ApiError, aunque el cuerpo no siga el contrato. */
export function toApiError(status: number, body: unknown): ApiError {
  if (isErrorBody(body)) return new ApiError(status, body);
  return new ApiError(status, {
    code: 'unexpected_response',
    message: 'Algo ha fallado. Inténtalo de nuevo en unos minutos.',
  });
}

export const networkError = () =>
  new ApiError(0, {
    code: NETWORK_ERROR_CODE,
    message: 'No hay conexión. Revisa tu red e inténtalo de nuevo.',
  });
