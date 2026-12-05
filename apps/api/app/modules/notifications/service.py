"""Feed de actividad y dispositivos para push (Fase 7)."""

import uuid
from datetime import datetime

from sqlalchemy import func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.keyset import KeysetCursor, decode_keyset, encode_keyset
from app.modules.notifications.errors import InvalidActivityCursorError
from app.modules.notifications.models import ActivityEvent, NotificationPreferences, PushToken
from app.modules.notifications.schemas import (
    ActivityActor,
    ActivityItem,
    ActivityPage,
    NotificationPreferencesBody,
)
from app.modules.profiles.errors import ProfileNotFoundError
from app.modules.profiles.models import Profile


def activity_page(
    session: Session, user_id: uuid.UUID, *, limit: int, cursor: str | None
) -> ActivityPage:
    """Avisos del usuario, los más recientes primero.

    Raises:
        InvalidActivityCursorError: cursor mal formado.
    """
    query = (
        select(ActivityEvent, Profile)
        .outerjoin(Profile, Profile.id == ActivityEvent.actor_id)
        .where(ActivityEvent.user_id == user_id)
        .order_by(ActivityEvent.created_at.desc(), ActivityEvent.id.desc())
        .limit(limit + 1)
    )
    if cursor is not None:
        after = decode_keyset(cursor, InvalidActivityCursorError)
        query = query.where(
            tuple_(ActivityEvent.created_at, ActivityEvent.id) < (after.created_at, after.row_id)
        )
    rows = session.execute(query).all()
    page = rows[:limit]
    next_cursor = None
    if len(rows) > limit:
        last = page[-1][0]
        next_cursor = encode_keyset(KeysetCursor(last.created_at, last.id))
    return ActivityPage(
        items=[_item(event, actor) for event, actor in page],
        next_cursor=next_cursor,
        unread_count=unread_count(session, user_id),
    )


def unread_count(session: Session, user_id: uuid.UUID) -> int:
    return int(
        session.scalar(
            select(func.count())
            .select_from(ActivityEvent)
            .where(ActivityEvent.user_id == user_id, ActivityEvent.read_at.is_(None))
        )
        or 0
    )


def mark_all_read(session: Session, user_id: uuid.UUID, *, now: datetime) -> None:
    """Marca como leídos todos los avisos del usuario. Idempotente."""
    session.execute(
        update(ActivityEvent)
        .where(ActivityEvent.user_id == user_id, ActivityEvent.read_at.is_(None))
        .values(read_at=now)
    )
    session.commit()


def register_push_token(
    session: Session, user_id: uuid.UUID, token: str, platform: str, *, now: datetime
) -> None:
    """Asocia el dispositivo al usuario. Si el token era de otro usuario (otra sesión en el mismo
    móvil), pasa a este: así nadie recibe avisos de una cuenta que ya no tiene abierta."""
    statement = insert(PushToken).values(
        token=token, user_id=user_id, platform=platform, created_at=now, last_seen_at=now
    )
    session.execute(
        statement.on_conflict_do_update(
            index_elements=[PushToken.token],
            set_={"user_id": user_id, "platform": platform, "last_seen_at": now},
        )
    )
    session.commit()


def unregister_push_token(session: Session, user_id: uuid.UUID, token: str) -> None:
    """Olvida el dispositivo (al cerrar sesión). Idempotente; solo borra tokens propios."""
    token_row = session.get(PushToken, token)
    if token_row is not None and token_row.user_id == user_id:
        session.delete(token_row)
        session.commit()


_PREFERENCE_FIELDS = tuple(NotificationPreferencesBody.model_fields)


def get_preferences(session: Session, user_id: uuid.UUID) -> NotificationPreferencesBody:
    """Preferencias de push; sin fila guardada, todo activado (también las horas de silencio)."""
    row = session.get(NotificationPreferences, user_id)
    if row is None:
        return NotificationPreferencesBody(**dict.fromkeys(_PREFERENCE_FIELDS, True))
    return NotificationPreferencesBody(**{name: getattr(row, name) for name in _PREFERENCE_FIELDS})


def update_preferences(
    session: Session, user_id: uuid.UUID, body: NotificationPreferencesBody, *, now: datetime
) -> NotificationPreferencesBody:
    """Guarda las preferencias completas (idempotente).

    Raises:
        ProfileNotFoundError: el usuario no tiene perfil.
    """
    if session.get(Profile, user_id) is None:
        raise ProfileNotFoundError
    values = body.model_dump()
    statement = insert(NotificationPreferences).values(user_id=user_id, updated_at=now, **values)
    session.execute(
        statement.on_conflict_do_update(
            index_elements=[NotificationPreferences.user_id],
            set_={**values, "updated_at": now},
        )
    )
    session.commit()
    return get_preferences(session, user_id)


def _item(event: ActivityEvent, actor: Profile | None) -> ActivityItem:
    return ActivityItem(
        id=event.id,
        kind=event.kind,
        title=event.title,
        body=event.body,
        link=event.link,
        payload=event.payload,
        actor=(
            ActivityActor(
                username=actor.username,
                display_name=actor.display_name,
                avatar_url=actor.avatar_url,
            )
            if actor is not None
            else None
        ),
        created_at=event.created_at,
        read=event.read_at is not None,
    )
