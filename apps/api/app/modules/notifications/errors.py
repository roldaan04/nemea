"""Errores de dominio de avisos."""

from fastapi import status

from app.core.errors import AppError


class InvalidActivityCursorError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="invalid_cursor",
            message="El cursor de paginación no es válido.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
