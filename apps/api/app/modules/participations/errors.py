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


class AttemptNotFoundError(AppError):
    """También para intentos de otro usuario: no se revela que existen."""

    def __init__(self) -> None:
        super().__init__(
            "attempt_not_found", "No encontramos ese intento.", status.HTTP_404_NOT_FOUND
        )


class ParticipationClosedError(AppError):
    """La participación ya no admite intentos: terminada o semana de Liga cerrada."""

    def __init__(self, state: str) -> None:
        super().__init__(
            "participation_closed",
            "Este reto ya está cerrado: no admite más intentos ni resultados.",
            status.HTTP_409_CONFLICT,
            details={"state": state},
        )


class AttemptLimitReachedError(AppError):
    """Regla R7: los intentos no se compran ni se amplían."""

    def __init__(self, max_attempts: int) -> None:
        super().__init__(
            "attempt_limit_reached",
            "Ya has usado todos los intentos de este reto.",
            status.HTTP_409_CONFLICT,
            details={"max_attempts": max_attempts},
        )


class AttemptInProgressError(AppError):
    def __init__(self, attempt_id: uuid.UUID) -> None:
        super().__init__(
            "attempt_in_progress",
            "Tienes un intento en curso. Termínalo o abandónalo antes de empezar otro.",
            status.HTTP_409_CONFLICT,
            details={"attempt_id": str(attempt_id)},
        )


class AttemptNotInProgressError(AppError):
    def __init__(self, status_value: str) -> None:
        super().__init__(
            "attempt_not_in_progress",
            "Este intento ya está cerrado.",
            status.HTTP_409_CONFLICT,
            details={"status": status_value},
        )


class RecordingNotStartedError(AppError):
    """Se pide subir o registrar un intento cuya grabación no se ha marcado como empezada."""

    def __init__(self) -> None:
        super().__init__(
            "recording_not_started",
            "Graba el intento antes de subir el vídeo.",
            status.HTTP_409_CONFLICT,
        )


class ResultOutOfRangeError(AppError):
    """Cotas técnicas provisionales (no regla de producto) del resultado manual."""

    def __init__(self, minimum: int, maximum: int) -> None:
        super().__init__(
            "result_out_of_range",
            "Revisa el resultado: el valor no es válido.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            details={"min": minimum, "max": maximum},
        )


class VideoTypeNotAllowedError(AppError):
    def __init__(self, allowed: list[str]) -> None:
        super().__init__(
            "video_type_not_allowed",
            "Ese formato de vídeo no es válido. Graba el intento desde la app.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            details={"allowed": allowed},
        )


class VideoMissingError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "video_missing",
            "No encontramos el vídeo del intento. Vuelve a subirlo.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class VideoTooLargeError(AppError):
    def __init__(self, max_bytes: int) -> None:
        super().__init__(
            "video_too_large",
            "El vídeo es demasiado grande.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            details={"max_bytes": max_bytes},
        )


class VideoDurationOutOfRangeError(AppError):
    def __init__(self, minimum_ms: int, maximum_ms: int) -> None:
        super().__init__(
            "video_duration_out_of_range",
            "La duración del vídeo no es válida.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            details={"min_ms": minimum_ms, "max_ms": maximum_ms},
        )
