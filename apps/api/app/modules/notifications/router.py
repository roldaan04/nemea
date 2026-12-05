"""Endpoints del feed de actividad y del registro de dispositivos para push (Fase 7)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.core.rate_limit import RateLimit
from app.modules.notifications import service
from app.modules.notifications.schemas import (
    EXPO_DEVICE_PATTERN,
    ActivityPage,
    NotificationPreferencesBody,
    PushTokenRegistration,
    UnreadCount,
)

router = APIRouter(tags=["notifications"])
DbSession = Annotated[Session, Depends(get_db)]

ACTIVITY_DEFAULT_LIMIT = 30
ACTIVITY_MAX_LIMIT = 100
_push_token_limit = RateLimit("push_token", limit=10, window_seconds=60)


def get_now() -> datetime:
    return datetime.now(UTC)


Now = Annotated[datetime, Depends(get_now)]


@router.get(
    "/me/activity",
    summary="Tu actividad",
    description="Avisos sociales y competitivos, los más recientes primero, con el número de "
    "no leídos.",
    response_model=ActivityPage,
    responses=error_responses(401, 422),
)
def get_activity(
    *,
    user: CurrentUser,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=ACTIVITY_MAX_LIMIT)] = ACTIVITY_DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> ActivityPage:
    return service.activity_page(session, user.id, limit=limit, cursor=cursor)


@router.get(
    "/me/activity/unread",
    summary="Avisos sin leer",
    description="Solo el contador, para el distintivo de la pestaña.",
    response_model=UnreadCount,
    responses=error_responses(401),
)
def get_unread_activity(user: CurrentUser, session: DbSession) -> UnreadCount:
    return UnreadCount(unread_count=service.unread_count(session, user.id))


@router.post(
    "/me/activity/read",
    summary="Marcar todo como leído",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=error_responses(401),
)
def mark_activity_read(user: CurrentUser, session: DbSession, now: Now) -> Response:
    service.mark_all_read(session, user.id, now=now)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/me/push-tokens",
    summary="Registrar este dispositivo para push",
    description="Idempotente. Si el token era de otra cuenta (otra sesión en el mismo móvil), "
    "pasa a la tuya.",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=error_responses(401, 422, 429),
    dependencies=[Depends(_push_token_limit)],
)
def register_push_token(
    body: PushTokenRegistration, user: CurrentUser, session: DbSession, now: Now
) -> Response:
    service.register_push_token(session, user.id, body.token, body.platform, now=now)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/me/push-tokens/{token}",
    summary="Dejar de recibir push en este dispositivo",
    description="Al cerrar sesión. Idempotente.",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=error_responses(401, 422),
)
def unregister_push_token(
    token: Annotated[str, Path(pattern=EXPO_DEVICE_PATTERN, max_length=200)],
    user: CurrentUser,
    session: DbSession,
) -> Response:
    service.unregister_push_token(session, user.id, token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me/notification-preferences",
    summary="Tus preferencias de avisos",
    description="Qué categorías recibes por push y si tienes horas de silencio (22:00–9:00, "
    "Madrid). Sin guardar nada, todo está activado. El feed de la app recibe siempre todo.",
    response_model=NotificationPreferencesBody,
    responses=error_responses(401),
)
def get_notification_preferences(
    user: CurrentUser, session: DbSession
) -> NotificationPreferencesBody:
    return service.get_preferences(session, user.id)


@router.put(
    "/me/notification-preferences",
    summary="Guardar tus preferencias de avisos",
    description="Sustituye las preferencias completas. Idempotente.",
    response_model=NotificationPreferencesBody,
    responses=error_responses(401, 404, 422),
)
def put_notification_preferences(
    body: NotificationPreferencesBody, user: CurrentUser, session: DbSession, now: Now
) -> NotificationPreferencesBody:
    return service.update_preferences(session, user.id, body, now=now)
