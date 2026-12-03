"""Consultas del círculo social: amigos, compañeros de grupo y bloqueos.

Las usan otros módulos (avisos, ranking de amigos) como API pública de `social`.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection
from typing import Literal

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, aliased

from app.modules.social.models import Friendship, GroupMember, UserBlock


def ordered_pair(a: uuid.UUID, b: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
    """Un par se guarda siempre como (menor, mayor): una sola fila por pareja."""
    return (a, b) if a < b else (b, a)


def friend_ids(session: Session, user_id: uuid.UUID) -> set[uuid.UUID]:
    """Amigos (amistad aceptada) del usuario."""
    return friends_of(session, [user_id])[user_id]


def friends_of(
    session: Session, user_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """Amigos de cada usuario de la lista, en una sola consulta."""
    result: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
    if not user_ids:
        return result
    ids = list(user_ids)
    rows = session.execute(
        select(Friendship.user_low, Friendship.user_high).where(
            Friendship.status == "accepted",
            or_(Friendship.user_low.in_(ids), Friendship.user_high.in_(ids)),
        )
    )
    wanted = set(ids)
    for low, high in rows:
        if low in wanted:
            result[low].add(high)
        if high in wanted:
            result[high].add(low)
    return result


def group_mates_of(
    session: Session, user_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """Compañeros de algún grupo de cada usuario de la lista (sin incluirse a sí mismo)."""
    result: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
    if not user_ids:
        return result
    mine = aliased(GroupMember)
    mate = aliased(GroupMember)
    rows = session.execute(
        select(mine.user_id, mate.user_id)
        .join(mate, and_(mate.group_id == mine.group_id, mate.user_id != mine.user_id))
        .where(mine.user_id.in_(list(user_ids)))
    )
    for user_id, mate_id in rows:
        result[user_id].add(mate_id)
    return result


def circles_of(
    session: Session, user_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """Círculo competitivo = amigos ∪ compañeros de grupo (a quien te importa adelantar)."""
    friends = friends_of(session, user_ids)
    mates = group_mates_of(session, user_ids)
    return {user_id: friends[user_id] | mates[user_id] for user_id in user_ids}


def are_friends(session: Session, a: uuid.UUID, b: uuid.UUID) -> bool:
    low, high = ordered_pair(a, b)
    friendship = session.get(Friendship, (low, high))
    return friendship is not None and friendship.status == "accepted"


Relationship = Literal["friend", "incoming_request"]


def relationship(session: Session, me: uuid.UUID, other: uuid.UUID) -> Relationship | None:
    """`friend` si sois amigos; `incoming_request` si `other` te ha pedido amistad y está pendiente.

    Una solicitud ENVIADA por ti no cuenta: pedir amistad no da acceso al perfil del otro.
    """
    if me == other:
        return None
    friendship = session.get(Friendship, ordered_pair(me, other))
    if friendship is None:
        return None
    if friendship.status == "accepted":
        return "friend"
    return "incoming_request" if friendship.requested_by == other else None


def blocked_between(session: Session, a: uuid.UUID, b: uuid.UUID) -> bool:
    """`True` si cualquiera de los dos ha bloqueado al otro."""
    return (
        session.scalar(
            select(UserBlock.blocker_id).where(
                or_(
                    and_(UserBlock.blocker_id == a, UserBlock.blocked_id == b),
                    and_(UserBlock.blocker_id == b, UserBlock.blocked_id == a),
                )
            )
        )
        is not None
    )
