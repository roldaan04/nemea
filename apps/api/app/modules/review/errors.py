"""Errores de dominio de la revisión de intentos."""

from fastapi import status

from app.core.errors import AppError


class StaffOnlyError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "staff_only", "No tienes permiso para revisar intentos.", status.HTTP_403_FORBIDDEN
        )


class CannotReviewOwnAttemptError(AppError):
    """Conflicto de interés: nadie valida sus propios intentos."""

    def __init__(self) -> None:
        super().__init__(
            "cannot_review_own_attempt",
            "No puedes revisar tus propios intentos.",
            status.HTTP_403_FORBIDDEN,
        )


class ReviewAttemptNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "attempt_not_found", "No encontramos ese intento.", status.HTTP_404_NOT_FOUND
        )


class AttemptNotReviewableError(AppError):
    """El intento no está registrado (en curso o abandonado): no hay nada que validar."""

    def __init__(self, status_value: str) -> None:
        super().__init__(
            "attempt_not_reviewable",
            "Este intento no tiene un resultado que revisar.",
            status.HTTP_409_CONFLICT,
            details={"status": status_value},
        )


class AttemptAlreadyReviewedError(AppError):
    """La validación es definitiva: no se cambia de validado a rechazado ni al revés."""

    def __init__(self, validation_status: str) -> None:
        super().__init__(
            "attempt_already_reviewed",
            "Este intento ya está revisado y la decisión es definitiva.",
            status.HTTP_409_CONFLICT,
            details={"validation_status": validation_status},
        )


class MfaRequiredError(AppError):
    """Personal con sesión sin segundo factor: el panel exige `aal2` (ADR 0012)."""

    def __init__(self) -> None:
        super().__init__(
            "mfa_required",
            "Para revisar intentos necesitas verificar tu identidad con el segundo factor.",
            status.HTTP_403_FORBIDDEN,
        )
