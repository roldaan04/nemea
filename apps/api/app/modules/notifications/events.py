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

from app.modules.notifications.models import ActivityEvent, NotificationPreferences
from app.modules.notifications.policy import category_of, quiet_push_after
from app.modules.social.circle import blocked_between

KIND_FRIEND_REQUEST = "friend_request"
KIND_FRIEND_ACCEPTED = "friend_accepted"
KIND_GROUP_JOINED = "group_joined"
KIND_GROUP_INVITE = "group_invite"
KIND_OVERTAKEN = "overtaken"
KIND_RECORD_BEATEN = "record_beaten"
KIND_ATTEMPT_VALIDATED = "attempt_validated"
KIND_ATTEMPT_REJECTED = "attempt_rejected"
KIND_LEAGUE_REMINDER = "league_reminder"
KIND_ACHIEVEMENT_UNLOCKED = "achievement_unlocked"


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


def format_result(value: int, metric_kind: str, unit_label: str | None) -> str:
    """«42 toques», «1.240 toques» o «11,95 s» (mismas reglas que el móvil)."""
    if metric_kind == "time":
        return f"{value / 1000:.2f}".replace(".", ",") + " s"
    amount = f"{value:,}".replace(",", ".")
    return f"{amount} {unit_label}" if unit_label else amount


def attempt_validated(
    *,
    participation_id: uuid.UUID,
    challenge_title: str,
    result: str,
    league_rank: int | None,
    league_points: int | None,
) -> Notice:
    """`result` ya viene formateado («42 toques», «11,95 s»). En Liga, puesto y puntos actuales."""
    if league_rank is not None and league_points is not None:
        body = (
            f"«{challenge_title}»: {result}. Vas {league_rank}.º y sumas {league_points} puntos "
            "esta semana."
        )
    else:
        body = f"«{challenge_title}»: {result} validado. ¿Lo superas?"
    return Notice(
        KIND_ATTEMPT_VALIDATED,
        "Intento validado",
        body,
        f"/participations/{participation_id}",
        {
            "participation_id": str(participation_id),
            "challenge_title": challenge_title,
            "result": result,
            "league_rank": league_rank,
            "league_points": league_points,
        },
    )


def attempt_rejected(*, participation_id: uuid.UUID, challenge_title: str, reason: str) -> Notice:
    return Notice(
        KIND_ATTEMPT_REJECTED,
        "Intento no validado",
        f"«{challenge_title}»: {reason}",
        f"/participations/{participation_id}",
        {
            "participation_id": str(participation_id),
            "challenge_title": challenge_title,
            "reason": reason,
        },
    )


def league_reminder(*, week: str, slots_left: int) -> Notice:
    """`week` (lunes «AAAA-MM-DD») deduplica: un recordatorio por semana (índice único)."""
    noun = "reto" if slots_left == 1 else "retos"
    verb = "Te queda" if slots_left == 1 else "Te quedan"
    return Notice(
        KIND_LEAGUE_REMINDER,
        "La semana se acaba",
        f"{verb} {slots_left} {noun} de Liga. El lunes se reinician: ¿los juegas?",
        "/challenges?tab=league",
        {"week": week, "slots_left": slots_left},
    )


def achievement_unlocked(*, key: str, title: str, reward_xp: int) -> Notice:
    return Notice(
        KIND_ACHIEVEMENT_UNLOCKED,
        "Logro desbloqueado",
        f"«{title}»: +{reward_xp} XP. Ahora a por el siguiente.",
        "/profile",
        {"key": key, "title": title, "reward_xp": reward_xp},
    )


def notify(
    session: Session,
    recipient_id: uuid.UUID,
    notice: Notice,
    *,
    actor_id: uuid.UUID | None,
    now: datetime,
) -> ActivityEvent | None:
    """Añade un aviso al feed del destinatario y decide su push. No hace commit.

    No avisa a uno mismo ni entre usuarios con un bloqueo en cualquier sentido. El feed recibe
    siempre el aviso; el push respeta las preferencias (decisión #31): categoría silenciada →
    `skipped`; horas de silencio → `push_after` a las 9:00 (Madrid).
    """
    if actor_id is not None and (
        actor_id == recipient_id or blocked_between(session, actor_id, recipient_id)
    ):
        return None
    push_status, push_after = _push_plan(session, recipient_id, notice.kind, now)
    event = ActivityEvent(
        user_id=recipient_id,
        kind=notice.kind,
        actor_id=actor_id,
        payload=notice.payload,
        title=notice.title,
        body=notice.body,
        link=notice.link,
        created_at=now,
        push_status=push_status,
        push_attempts=0,
        push_after=push_after,
    )
    session.add(event)
    return event


def _push_plan(
    session: Session, user_id: uuid.UUID, kind: str, now: datetime
) -> tuple[str, datetime | None]:
    preferences = session.get(NotificationPreferences, user_id)
    if preferences is None:  # sin fila: todo activado, con horas de silencio
        return "pending", quiet_push_after(now)
    category = category_of(kind)
    if category is not None and not getattr(preferences, category):
        return "skipped", None
    return "pending", quiet_push_after(now) if preferences.quiet_hours else None
