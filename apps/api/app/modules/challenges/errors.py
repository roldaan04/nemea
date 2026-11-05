"""Errores de dominio del catálogo (mapeados al contrato {code, message, details})."""

from fastapi import status

from app.core.errors import AppError


class ChallengeNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "challenge_not_found",
            "Este reto no existe o ya no está disponible.",
            status.HTTP_404_NOT_FOUND,
        )


class InvalidCursorError(AppError):
    """Cursor manipulado, de otra versión o creado con otro filtro."""

    def __init__(self) -> None:
        super().__init__(
            "invalid_cursor",
            "No hemos podido cargar más retos. Vuelve a abrir el listado.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class IncompleteChallengeError(RuntimeError):
    """Un reto publicado sin un campo obligatorio.

    No debería ocurrir nunca: el CHECK `published_complete` lo impide en la BD. Si ocurre, es un
    fallo interno (500), no un error del cliente.
    """
