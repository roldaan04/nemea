"""Errores de dominio de rankings (mapeados al contrato {code, message, details})."""

from fastapi import status

from app.core.errors import AppError


class InvalidLeagueWeekError(AppError):
    """La semana pedida no es un lunes o aún no ha empezado."""

    def __init__(self) -> None:
        super().__init__(
            "invalid_league_week",
            "La semana de Liga empieza en lunes y no puede ser futura.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
