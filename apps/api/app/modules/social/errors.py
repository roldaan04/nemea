"""Errores de dominio de la capa social."""

from fastapi import status

from app.core.errors import AppError


class UserNotFoundError(AppError):
    """También para usuarios bloqueados: no se revela que existe un bloqueo."""

    def __init__(self) -> None:
        super().__init__(
            code="user_not_found",
            message="No encontramos a nadie con ese nombre de usuario.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class CannotBefriendYourselfError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="cannot_befriend_yourself",
            message="No puedes enviarte una solicitud a ti mismo.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class AlreadyFriendsError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="already_friends",
            message="Ya sois amigos.",
            status_code=status.HTTP_409_CONFLICT,
        )


class FriendRequestNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="friend_request_not_found",
            message="Esa solicitud ya no existe.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class NotFriendsError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="not_friends",
            message="Solo puedes ver el perfil de tus amigos.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class InviteNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="invite_not_found",
            message="Ese código de invitación no existe o ya no es válido.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class GroupNotFoundError(AppError):
    """También si no eres miembro: no se revela qué grupos existen."""

    def __init__(self) -> None:
        super().__init__(
            code="group_not_found",
            message="No encontramos ese grupo.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class GroupOwnerOnlyError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="group_owner_only",
            message="Solo quien creó el grupo puede hacer esto.",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class GroupLimitReachedError(AppError):
    def __init__(self, limit: int) -> None:
        super().__init__(
            code="group_limit_reached",
            message=f"Ya has creado {limit} grupos, el máximo por ahora.",
            status_code=status.HTTP_409_CONFLICT,
            details={"limit": limit},
        )


class GroupFullError(AppError):
    def __init__(self, limit: int) -> None:
        super().__init__(
            code="group_full",
            message=f"Este grupo ya tiene {limit} miembros, el máximo.",
            status_code=status.HTTP_409_CONFLICT,
            details={"limit": limit},
        )


class InvalidGroupNameError(AppError):
    def __init__(self, minimum: int, maximum: int) -> None:
        super().__init__(
            code="invalid_group_name",
            message=f"El nombre del grupo debe tener entre {minimum} y {maximum} caracteres.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            details={"min": minimum, "max": maximum},
        )


class CannotRemoveOwnerError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="cannot_remove_owner",
            message="No puedes expulsar a quien creó el grupo.",
            status_code=status.HTTP_409_CONFLICT,
        )
