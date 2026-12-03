"""Endpoints del perfil propio.

Todas las rutas operan sobre `/me` (el usuario del token): ningún endpoint acepta el id de otro
usuario, así que cada uno solo puede leer y modificar lo suyo por construcción.
"""

from datetime import UTC, datetime
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Path, Request, Response, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.core.rate_limit import RateLimit
from app.modules.profiles import service
from app.modules.profiles.policy import USERNAME_CHANGE_COOLDOWN
from app.modules.profiles.schemas import (
    MeResponse,
    ProfileCreate,
    ProfileUpdate,
    UsernameAvailability,
)

router = APIRouter(tags=["profiles"])
DbSession = Annotated[Session, Depends(get_db)]

_CREATE_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {"description": "El perfil ya existía (reintento)"},
    **error_responses(401, 409, 410, 422, 429),
}

# Límites por usuario (valores de política; ver ADR 0002 sobre la instancia única).
_create_limit = RateLimit("profile_create", limit=10, window_seconds=60)
_update_limit = RateLimit("profile_update", limit=20, window_seconds=60)
_availability_limit = RateLimit("username_availability", limit=30, window_seconds=60)
_delete_limit = RateLimit("account_delete", limit=5, window_seconds=3600)


def get_clock(request: Request) -> service.Clock:
    """Instante actual (UTC) y fecha de hoy en la zona de negocio (edad, plazos)."""
    now = datetime.now(UTC)
    zone = ZoneInfo(request.app.state.settings.business_timezone)
    return service.Clock(now=now, today=now.astimezone(zone).date())


RequestClock = Annotated[service.Clock, Depends(get_clock)]


@router.get(
    "/me",
    summary="Mi perfil",
    description="Perfil del usuario autenticado. 404 `profile_not_found` si aún no lo ha creado.",
    response_model=MeResponse,
    responses=error_responses(401, 404),
)
def get_me(user: CurrentUser, session: DbSession, clock: RequestClock) -> MeResponse:
    profile = service.get_profile(session, user.id)
    return service.to_me_response(profile, user, clock.now)


@router.post(
    "/me/profile",
    summary="Crear mi perfil",
    description=(
        "Se llama tras verificar el email. Idempotente: repetirla con el mismo username devuelve "
        "200 con el perfil existente. Valida edad mínima, aceptación de términos y username."
    ),
    response_model=MeResponse,
    status_code=status.HTTP_201_CREATED,
    responses=_CREATE_RESPONSES,
    dependencies=[Depends(_create_limit)],
)
def create_my_profile(
    *,
    request: Request,
    data: ProfileCreate,
    response: Response,
    user: CurrentUser,
    session: DbSession,
    clock: RequestClock,
) -> MeResponse:
    profile, created = service.create_profile(
        session,
        user,
        data,
        clock,
        admin=request.app.state.supabase_admin,
        storage=request.app.state.supabase_storage,
    )
    if not created:
        response.status_code = status.HTTP_200_OK
    return service.to_me_response(profile, user, clock.now)


@router.patch(
    "/me",
    summary="Editar mi perfil",
    description=f"Edición parcial: username (una vez cada {USERNAME_CHANGE_COOLDOWN.days} días), "
    "nombre visible y consentimiento de comunicaciones comerciales. La fecha de nacimiento no "
    "se edita.",
    response_model=MeResponse,
    responses=error_responses(401, 404, 409, 422, 429),
    dependencies=[Depends(_update_limit)],
)
def update_me(
    request: Request,
    data: ProfileUpdate,
    user: CurrentUser,
    session: DbSession,
    clock: RequestClock,
) -> MeResponse:
    profile = service.update_profile(
        session,
        user.id,
        data,
        clock,
        admin=request.app.state.supabase_admin,
        storage=request.app.state.supabase_storage,
    )
    return service.to_me_response(profile, user, clock.now)


@router.delete(
    "/me",
    summary="Eliminar mi cuenta",
    description="Borra el perfil, sus participaciones, intentos y vídeos, y el usuario de "
    "Supabase Auth. Irreversible e idempotente.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(401, 429, 503),
    dependencies=[Depends(_delete_limit)],
)
def delete_me(
    request: Request, user: CurrentUser, session: DbSession, clock: RequestClock
) -> Response:
    service.delete_account(
        session,
        user.id,
        request.app.state.supabase_admin,
        clock,
        storage=request.app.state.supabase_storage,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/usernames/{username}/availability",
    summary="Disponibilidad de username",
    description="Indica si un username es válido y está libre. Requiere sesión (evita el "
    "rastreo anónimo de usuarios) y tiene límite de peticiones.",
    response_model=UsernameAvailability,
    responses=error_responses(401, 429),
    dependencies=[Depends(_availability_limit)],
)
def username_availability(
    request: Request,
    username: Annotated[str, Path(max_length=64)],
    _user: CurrentUser,
    session: DbSession,
) -> UsernameAvailability:
    return service.check_username(session, username, admin=request.app.state.supabase_admin)
