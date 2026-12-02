"""Errores de dominio de Liga y participaciones (contrato {code, message, details})."""

import uuid
from datetime import datetime

from fastapi import status

from app.core.errors import AppError
from app.modules.participations.policy import LEAGUE_SLOTS_PER_WEEK


class ParticipationNotFoundError(AppError):
    """También para participaciones de otro usuario: no se revela que existen."""

    def __init__(self) -> None:
        super().__init__(
            "participation_not_found",
            "No encontramos esa participación.",
            status.HTTP_404_NOT_FOUND,
        )


class ChallengeNotLeagueEligibleError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "challenge_not_league_eligible",
            "Este reto es solo libre: no se puede jugar como reto de Liga.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class LeagueSlotsExhaustedError(AppError):
    def __init__(self, resets_at: datetime) -> None:
        super().__init__(
            "league_slots_exhausted",
            f"Ya has usado tus {LEAGUE_SLOTS_PER_WEEK} retos de Liga de esta semana.",
            status.HTTP_409_CONFLICT,
            details={"slots_total": LEAGUE_SLOTS_PER_WEEK, "resets_at": resets_at.isoformat()},
        )


class LeagueChallengeAlreadyUsedError(AppError):
    def __init__(self, participation_id: uuid.UUID) -> None:
        super().__init__(
            "league_challenge_already_used",
            "Ya has usado este reto como reto de Liga esta semana.",
            status.HTTP_409_CONFLICT,
            details={"participation_id": str(participation_id)},
        )


class FreeParticipationActiveError(AppError):
    def __init__(self, participation_id: uuid.UUID) -> None:
        super().__init__(
            "free_participation_active",
            "Ya tienes este reto en marcha en modo Libre. Termínalo antes de empezar otro.",
            status.HTTP_409_CONFLICT,
            details={"participation_id": str(participation_id)},
        )


class IdempotencyKeyReusedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "idempotency_key_reused",
            "Esta operación ya se hizo con otros datos. Vuelve a intentarlo desde el principio.",
            status.HTTP_409_CONFLICT,
        )


class InvalidParticipationCursorError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "invalid_cursor",
            "No hemos podido cargar más retos. Vuelve a abrir el listado.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
