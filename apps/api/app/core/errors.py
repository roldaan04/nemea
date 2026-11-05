"""Errores de la API con formato único `{code, message, details}`.

- Los servicios lanzan `AppError` (o subclases de dominio: `LeagueSlotsExhausted`, …).
- Un único conjunto de handlers traduce cualquier error a ese formato con el HTTP correcto.
- Nunca se exponen trazas, SQL ni mensajes internos al cliente.
"""

from http import HTTPStatus
from typing import Any

import structlog
from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.request_context import REQUEST_ID_HEADER, current_request_id

logger = structlog.get_logger("app.errors")


class ErrorResponse(BaseModel):
    """Contrato de error de la API (documentado en OpenAPI)."""

    code: str
    message: str
    details: dict[str, Any] | list[Any] | None = None


class AppError(Exception):
    """Error esperado de la aplicación. Base de los errores de dominio."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: dict[str, Any] | list[Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        # Cabeceras HTTP adicionales (p. ej. `WWW-Authenticate`, `Retry-After`).
        self.headers = headers


_ERROR_DESCRIPTIONS = {
    401: "Sin sesión o sesión no válida",
    403: "Sin permiso",
    404: "No encontrado",
    409: "Conflicto con el estado actual",
    410: "Recurso eliminado",
    422: "Datos no válidos",
    429: "Demasiadas peticiones",
    503: "Servicio no disponible temporalmente",
}


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """Declaración OpenAPI de las respuestas de error de un endpoint (todas con ErrorResponse)."""
    return {
        code: {"model": ErrorResponse, "description": _ERROR_DESCRIPTIONS.get(code, "Error")}
        for code in status_codes
    }


# (code, mensaje por defecto en español) para los errores HTTP genéricos de Starlette.
_HTTP_ERRORS = {
    status.HTTP_401_UNAUTHORIZED: ("unauthorized", "Necesitas iniciar sesión."),
    status.HTTP_403_FORBIDDEN: ("forbidden", "No tienes permiso para hacer esto."),
    status.HTTP_404_NOT_FOUND: ("not_found", "No hemos encontrado lo que buscas."),
    status.HTTP_405_METHOD_NOT_ALLOWED: ("method_not_allowed", "Método no permitido."),
}


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    *,
    details: dict[str, Any] | list[Any] | None = None,
    extra_headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(code=code, message=message, details=details)
    headers = dict(extra_headers or {})
    if request_id := current_request_id(request):
        headers[REQUEST_ID_HEADER] = request_id
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(body, exclude_none=False),
        headers=headers,
    )


async def _handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # noqa: S101 - garantizado por el registro del handler
    logger.info("app_error", code=exc.code, status_code=exc.status_code)
    return _error_response(
        request,
        exc.status_code,
        exc.code,
        exc.message,
        details=exc.details,
        extra_headers=exc.headers,
    )


async def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    # Solo ubicación, mensaje y tipo: nunca se devuelve el valor recibido (podría ser sensible).
    details = [
        {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return _error_response(
        request,
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "validation_error",
        "Los datos enviados no son válidos.",
        details=details,
    )


async def _handle_http_exception(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)  # noqa: S101
    code, default_message = _HTTP_ERRORS.get(
        exc.status_code, ("http_error", "Error en la petición.")
    )
    # El detalle genérico de Starlette ("Not Found") se sustituye; uno propio se respeta.
    is_generic = exc.detail == HTTPStatus(exc.status_code).phrase
    message = exc.detail if isinstance(exc.detail, str) and not is_generic else default_message
    return _error_response(request, exc.status_code, code, message)


async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_error", error_type=type(exc).__name__)
    return _error_response(
        request,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "internal_error",
        "Ha ocurrido un error inesperado. Inténtalo de nuevo más tarde.",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, _handle_unexpected)
