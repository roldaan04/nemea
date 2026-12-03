"""Crear avisos (feed + push). API pública del módulo para el resto de la API.

Los textos se componen aquí, en español y con el tono de la marca, a partir de un `kind` y un
`payload`; el móvil muestra `title`/`body` tal cual y navega a `link` (ruta de la app, sin
esquema: no depende del nombre de la marca).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.modules.notifications.models import ActivityEvent
from app.modules.social.circle import blocked_between

KIND_FRIEND_REQUEST = "friend_request"
KIND_FRIEND_ACCEPTED = "friend_accepted"
KIND_GROUP_JOINED = "group_joined"
KIND_GROUP_INVITE = "group_invite"
KIND_OVERTAKEN = "overtaken"
KIND_RECORD_BEATEN = "record_beaten"


@dataclass(frozen=True, slots=True)
class Notice:
    kind: str
    title: str
    body: str
    link: str
    payload: dict[str, Any]


def friend_request(actor_username: str) -> Notice:
    return Notice(
        KIND_FRIEND_REQUEST,
        "Nueva solicitud de amistad",
        f"@{actor_username} quiere competir contigo. ¿Aceptas?",
        "/friends?tab=requests",
        {"username": actor_username},
    )


def friend_accepted(actor_username: str, actor_id: uuid.UUID) -> Notice:
    return Notice(
        KIND_FRIEND_ACCEPTED,
        "Ya sois amigos",
        f"@{actor_username} y tú ya sois amigos. A ver quién puntúa más.",
        f"/users/{actor_id}",
        {"username": actor_username},
    )


def group_joined(actor_username: str, group_id: uuid.UUID, group_name: str) -> Notice:
    return Notice(
        KIND_GROUP_JOINED,
        group_name,
        f"@{actor_username} se ha unido a tu grupo «{group_name}».",
        f"/groups/{group_id}",
        {"username": actor_username, "group_id": str(group_id), "group_name": group_name},
    )


def group_invite(
    actor_username: str, group_id: uuid.UUID, group_name: str, *, code: str, link: str
) -> Notice:
    """`link` es la vista previa del grupo con «Unirme»; `code` deduplica invitaciones."""
    return Notice(
        KIND_GROUP_INVITE,
        group_name,
        f"@{actor_username} te invita a su grupo «{group_name}». ¿Entras a competir?",
        link,
        {
            "username": actor_username,
            "group_id": str(group_id),
            "group_name": group_name,
            "code": code,
        },
    )


def overtaken(actor_username: str, season_id: str, margin: int) -> Notice:
    noun = "punto" if margin == 1 else "puntos"
    return Notice(
        KIND_OVERTAKEN,
        "Te han superado",
        f"@{actor_username} te ha adelantado en la temporada por {margin} {noun}. "
        "¿Recuperas tu puesto?",
        "/ranking?tab=friends",
        {"username": actor_username, "season_id": season_id, "margin": margin},
    )


def record_beaten(
    actor_username: str, challenge_id: uuid.UUID, challenge_title: str, *, value: int, yours: int
) -> Notice:
    return Notice(
        KIND_RECORD_BEATEN,
        "Han superado tu récord",
        f"@{actor_username} ha batido tu récord en «{challenge_title}». ¿Respondes?",
        f"/challenges/{challenge_id}",
        {
            "username": actor_username,
            "challenge_id": str(challenge_id),
            "challenge_title": challenge_title,
            "value": value,
            "yours": yours,
        },
    )


def notify(
    session: Session,
    recipient_id: uuid.UUID,
    notice: Notice,
    *,
    actor_id: uuid.UUID | None,
    now: datetime,
) -> ActivityEvent | None:
    """Añade un aviso al feed del destinatario y lo deja pendiente de push. No hace commit.

    No avisa a uno mismo ni entre usuarios con un bloqueo en cualquier sentido.
    """
    if actor_id is not None and (
        actor_id == recipient_id or blocked_between(session, actor_id, recipient_id)
    ):
        return None
    event = ActivityEvent(
        user_id=recipient_id,
        kind=notice.kind,
        actor_id=actor_id,
        payload=notice.payload,
        title=notice.title,
        body=notice.body,
        link=notice.link,
        created_at=now,
        push_status="pending",
        push_attempts=0,
    )
    session.add(event)
    return event
