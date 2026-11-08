"""Errores de dominio del perfil (mapeados al contrato {code, message, details})."""

from datetime import datetime

from fastapi import status

from app.core.errors import AppError
from app.modules.profiles.policy import (
    CURRENT_TERMS_VERSION,
    DISPLAY_NAME_MAX_LENGTH,
    MIN_AGE_YEARS,
    USERNAME_CHANGE_COOLDOWN,
)


class ProfileNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "profile_not_found", "Aún no has creado tu perfil.", status.HTTP_404_NOT_FOUND
        )


class ProfileAlreadyExistsError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "profile_already_exists", "Ya tienes un perfil creado.", status.HTTP_409_CONFLICT
        )


class AccountDeletedError(AppError):
    def __init__(self) -> None:
        super().__init__("account_deleted", "Esta cuenta se ha eliminado.", status.HTTP_410_GONE)


class UsernameTakenError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "username_taken", "Ese nombre de usuario ya está cogido.", status.HTTP_409_CONFLICT
        )


class UsernameInvalidError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "username_invalid",
            "Usa de 3 a 20 caracteres: letras minúsculas, números, «_» o «.» "
            "(sin empezar ni acabar en punto ni repetirlo).",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class UsernameReservedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "username_reserved",
            "Ese nombre de usuario está reservado. Prueba con otro.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class UsernameChangeTooSoonError(AppError):
    def __init__(self, available_at: datetime) -> None:
        super().__init__(
            "username_change_too_soon",
            "Solo puedes cambiar tu nombre de usuario una vez cada "
            f"{USERNAME_CHANGE_COOLDOWN.days} días.",
            status.HTTP_409_CONFLICT,
            details={"available_at": available_at.isoformat()},
        )


class DisplayNameInvalidError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "display_name_invalid",
            f"Tu nombre debe tener entre 1 y {DISPLAY_NAME_MAX_LENGTH} caracteres.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class DisplayNameReservedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "display_name_reserved",
            "Ese nombre usa una palabra reservada (como el nombre de la app o «admin»). "
            "Prueba con otro.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class BirthDateInvalidError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "birth_date_invalid",
            "Revisa tu fecha de nacimiento.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class AgeRequirementNotMetError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "age_requirement_not_met",
            f"Para usar la app tienes que tener al menos {MIN_AGE_YEARS} años.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            details={"min_age": MIN_AGE_YEARS},
        )


class TermsNotAcceptedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "terms_not_accepted",
            "Tienes que aceptar los Términos y la Política de privacidad.",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class TermsOutdatedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "terms_outdated",
            "Los términos han cambiado. Actualiza la app para continuar.",
            status.HTTP_409_CONFLICT,
            details={"current_version": CURRENT_TERMS_VERSION},
        )
