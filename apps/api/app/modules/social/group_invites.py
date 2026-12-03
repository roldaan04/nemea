"""Invitar a amigos a un grupo ya creado (Fase 7, decisión del 2026-12-03).

No hay invitaciones guardadas ni aceptación pendiente: cada amigo recibe un aviso (feed + push)
que abre la vista previa del grupo con «Unirme». Entrar sigue siendo `groups.join_group` con el
código, así el cupo de miembros y el «se ha unido» no se duplican aquí.

- Invita cualquier miembro (todos ven ya el código).
- Solo a amigos que no son miembros; el resto de ids se ignora sin error (la amistad pudo
  cambiar entre que el móvil cargó la lista y el envío).
- Un aviso por (grupo, amigo, código): repetir no hace spam. Si el dueño regenera el código, el
  aviso viejo ya no sirve y se puede volver a invitar.

Concurrencia: bloquea la FILA del grupo (como entrar o salir), así dos envíos simultáneos no
avisan dos veces a la misma persona.
"""

import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.notifications import events
from app.modules.notifications.models import ActivityEvent
from app.modules.profiles.models import Profile
from app.modules.social.circle import friend_ids
from app.modules.social.errors import GroupNotFoundError
from app.modules.social.groups import GROUP_INVITE_PATH, member_ids
from app.modules.social.models import Group, GroupMember
from app.modules.social.schemas import GroupInvitesResult


def invite_friends(
    session: Session,
    me: uuid.UUID,
    group_id: uuid.UUID,
    user_ids: Collection[uuid.UUID],
    *,
    now: datetime,
) -> GroupInvitesResult:
    """Avisa a los amigos elegidos para que entren al grupo. Hace commit.

    Returns:
        A quién se ha avisado ahora (sin los ya avisados con este código ni los que no valen).

    Raises:
        GroupNotFoundError: el grupo no existe o no eres miembro.
    """
    group = session.scalar(
        select(Group)
        .where(Group.id == group_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if group is None or session.get(GroupMember, (group_id, me)) is None:
        raise GroupNotFoundError
    eligible = (set(user_ids) & friend_ids(session, me)) - set(member_ids(session, group_id))
    targets = sorted(eligible - _already_invited(session, group, eligible))
    inviter = session.get_one(Profile, me)
    notice = events.group_invite(
        inviter.username,
        group.id,
        group.name,
        code=group.invite_code,
        link=GROUP_INVITE_PATH.format(code=group.invite_code),
    )
    invited = [
        target
        for target in targets
        if events.notify(session, target, notice, actor_id=me, now=now) is not None
    ]
    session.commit()
    return GroupInvitesResult(invited=invited)


def _already_invited(
    session: Session, group: Group, candidates: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    if not candidates:
        return set()
    return set(
        session.scalars(
            select(ActivityEvent.user_id).where(
                ActivityEvent.kind == events.KIND_GROUP_INVITE,
                ActivityEvent.user_id.in_(list(candidates)),
                ActivityEvent.payload["group_id"].astext == str(group.id),
                ActivityEvent.payload["code"].astext == group.invite_code,
            )
        )
    )
