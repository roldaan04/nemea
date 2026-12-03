"""Errores de dominio de la economía."""

from fastapi import status

from app.core.errors import AppError


class InsufficientCoinsError(AppError):
    def __init__(self, *, cost: int, balance: int) -> None:
        super().__init__(
            code="insufficient_coins",
            message="No tienes monedas suficientes para este reto Libre.",
            status_code=status.HTTP_409_CONFLICT,
            details={"cost": cost, "balance": balance},
        )


class CelebrationNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="celebration_not_found",
            message="No encontramos esa celebración.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class InvalidMovementCursorError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="invalid_cursor",
            message="No hemos podido cargar más movimientos. Vuelve a abrir el monedero.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
