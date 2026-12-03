"""Grupos privados con ranking (Fase 7, ADR 0008).

- Cualquiera crea hasta `max_owned_groups` grupos de hasta `max_group_members` miembros
  (`policy.SOCIAL_V1`). Se entra con el código o el enlace; no hay chat (moderación, #15).
- El dueño renombra, expulsa, regenera el código y borra. Si el dueño se va (o borra su cuenta),
  el grupo pasa al miembro más antiguo; si no queda nadie, se borra.
- El ranking del grupo usa los mismos puntos de Liga (R19): un grupo no da puntos (R18).

Concurrencia: crear toma el cerrojo del usuario (cupo de grupos propios); entrar, salir,
expulsar y transferir bloquean la FILA del grupo (`FOR UPDATE`), así el cupo de miembros no se
supera con entradas simultáneas. Ninguna operación toma un cerrojo de usuario con un grupo
bloqueado, salvo el borrado de cuenta, que toma el suyo PRIMERO (orden usuario → grupo).
"""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.locks import lock_user
from app.modules.notifications import events
from app.modules.profiles.models import Profile
from app.modules.social.codes import free_invite_code
from app.modules.social.errors import (
    CannotRemoveOwnerError,
    GroupFullError,
    GroupLimitReachedError,
    GroupNotFoundError,
    GroupOwnerOnlyError,
    InvalidGroupNameError,
    InviteNotFoundError,
)
from app.modules.social.friends import summary
from app.modules.social.models import Group, GroupMember
from app.modules.social.policy import (
    CURRENT_SOCIAL,
    normalize_group_name,
    normalize_invite_code,
)
from app.modules.social.schemas import (
    GroupDetail,
    GroupInvitePreview,
    GroupList,
    GroupMemberItem,
    GroupSummary,
)

GROUP_INVITE_PATH = "/join/{code}"


def create_group(session: Session, me: uuid.UUID, raw_name: str, *, now: datetime) -> GroupDetail:
    """Crea un grupo con el usuario como dueño y primer miembro. Hace commit.

    Raises:
        InvalidGroupNameError, GroupLimitReachedError.
    """
    name = _valid_name(raw_name)
    lock_user(session, me)
    owned = _owned_count(session, me)
    if owned >= CURRENT_SOCIAL.max_owned_groups:
        raise GroupLimitReachedError(CURRENT_SOCIAL.max_owned_groups)
    group = Group(
        id=uuid.uuid4(),
        name=name,
        owner_id=me,
        invite_code=free_invite_code(session),
        created_at=now,
    )
    session.add(group)
    session.flush()
    session.add(GroupMember(group_id=group.id, user_id=me, joined_at=now))
    session.commit()
    return group_detail(session, me, group.id)


def list_groups(session: Session, me: uuid.UUID) -> GroupList:
    """Tus grupos (los creados por ti primero), con su número de miembros."""
    counts = (
        select(GroupMember.group_id, func.count().label("members"))
        .group_by(GroupMember.group_id)
        .subquery()
    )
    rows = session.execute(
        select(Group, counts.c.members)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .join(counts, counts.c.group_id == Group.id)
        .where(GroupMember.user_id == me)
        .order_by((Group.owner_id != me), Group.name)
    ).all()
    return GroupList(
        items=[
            GroupSummary(id=g.id, name=g.name, member_count=int(n), is_owner=g.owner_id == me)
            for g, n in rows
        ],
        owned_count=sum(1 for g, _ in rows if g.owner_id == me),
        max_owned=CURRENT_SOCIAL.max_owned_groups,
    )


def group_detail(session: Session, me: uuid.UUID, group_id: uuid.UUID) -> GroupDetail:
    """Raises: GroupNotFoundError si no existe o no eres miembro."""
    group = require_membership(session, me, group_id)
    rows = session.execute(
        select(Profile, GroupMember.joined_at)
        .join(GroupMember, GroupMember.user_id == Profile.id)
        .where(GroupMember.group_id == group_id)
        .order_by((Profile.id != group.owner_id), GroupMember.joined_at, Profile.username)
    ).all()
    return GroupDetail(
        id=group.id,
        name=group.name,
        invite_code=group.invite_code,
        invite_path=GROUP_INVITE_PATH.format(code=group.invite_code),
        is_owner=group.owner_id == me,
        member_count=len(rows),
        max_members=CURRENT_SOCIAL.max_group_members,
        members=[
            GroupMemberItem(user=summary(p), joined_at=joined, is_owner=p.id == group.owner_id)
            for p, joined in rows
        ],
    )


def rename_group(
    session: Session, me: uuid.UUID, group_id: uuid.UUID, raw_name: str
) -> GroupDetail:
    """Raises: GroupNotFoundError, GroupOwnerOnlyError, InvalidGroupNameError."""
    name = _valid_name(raw_name)
    group = _owned(session, me, group_id)
    group.name = name
    session.commit()
    return group_detail(session, me, group_id)


def delete_group(session: Session, me: uuid.UUID, group_id: uuid.UUID) -> None:
    """Raises: GroupNotFoundError, GroupOwnerOnlyError."""
    session.delete(_owned(session, me, group_id))
    session.commit()


def rotate_code(session: Session, me: uuid.UUID, group_id: uuid.UUID) -> GroupDetail:
    """Nuevo código: el enlace anterior deja de servir (quien ya entró sigue dentro)."""
    group = _owned(session, me, group_id)
    group.invite_code = free_invite_code(session)
    session.commit()
    return group_detail(session, me, group_id)


def preview_invite(session: Session, me: uuid.UUID, raw_code: str) -> GroupInvitePreview:
    """Lo que ves antes de unirte. Raises: InviteNotFoundError."""
    group = _by_code(session, raw_code, lock=False)
    owner = session.get(Profile, group.owner_id)
    if owner is None:  # imposible por la FK en cascada; por si acaso, no se revela nada
        raise InviteNotFoundError
    return GroupInvitePreview(
        group_id=group.id,
        name=group.name,
        owner=summary(owner),
        member_count=_member_count(session, group.id),
        max_members=CURRENT_SOCIAL.max_group_members,
        is_member=session.get(GroupMember, (group.id, me)) is not None,
    )


def join_group(session: Session, me: uuid.UUID, raw_code: str, *, now: datetime) -> GroupDetail:
    """Entra en el grupo del código. Idempotente si ya eres miembro. Hace commit.

    Raises:
        InviteNotFoundError, GroupFullError.
    """
    group = _by_code(session, raw_code, lock=True)
    if session.get(GroupMember, (group.id, me)) is None:
        if _member_count(session, group.id) >= CURRENT_SOCIAL.max_group_members:
            raise GroupFullError(CURRENT_SOCIAL.max_group_members)
        session.add(GroupMember(group_id=group.id, user_id=me, joined_at=now))
        actor = session.get(Profile, me)
        if actor is not None:
            notice = events.group_joined(actor.username, group.id, group.name)
            events.notify(session, group.owner_id, notice, actor_id=me, now=now)
        session.commit()
    return group_detail(session, me, group.id)


def leave_group(session: Session, me: uuid.UUID, group_id: uuid.UUID) -> None:
    """Sale del grupo; si eras el dueño, pasa al más antiguo o se borra. Hace commit.

    Raises: GroupNotFoundError.
    """
    group = _locked(session, group_id)
    membership = session.get(GroupMember, (group_id, me)) if group is not None else None
    if group is None or membership is None:
        raise GroupNotFoundError
    session.delete(membership)
    session.flush()
    if group.owner_id == me:
        _hand_over(session, group)
    session.commit()


def remove_member(
    session: Session, me: uuid.UUID, group_id: uuid.UUID, member_id: uuid.UUID
) -> None:
    """Expulsa a un miembro (solo el dueño). Idempotente si ya no estaba.

    Raises: GroupNotFoundError, GroupOwnerOnlyError, CannotRemoveOwnerError.
    """
    group = _owned(session, me, group_id)
    if member_id == group.owner_id:
        raise CannotRemoveOwnerError
    membership = session.get(GroupMember, (group_id, member_id))
    if membership is not None:
        session.delete(membership)
    session.commit()


def member_ids(session: Session, group_id: uuid.UUID) -> list[uuid.UUID]:
    return list(
        session.scalars(select(GroupMember.user_id).where(GroupMember.group_id == group_id))
    )


def require_membership(session: Session, me: uuid.UUID, group_id: uuid.UUID) -> Group:
    """Raises: GroupNotFoundError si no existe o no eres miembro (no se distingue)."""
    group = session.get(Group, group_id)
    if group is None or session.get(GroupMember, (group_id, me)) is None:
        raise GroupNotFoundError
    return group


def hand_over_owned_groups(session: Session, user_id: uuid.UUID) -> None:
    """Antes de borrar una cuenta: sus grupos pasan al miembro más antiguo (o se borran si no
    queda nadie). Quien llama ya tiene el cerrojo del usuario. No hace commit."""
    owned = list(
        session.scalars(
            select(Group).where(Group.owner_id == user_id).order_by(Group.id).with_for_update()
        )
    )
    for group in owned:
        membership = session.get(GroupMember, (group.id, user_id))
        if membership is not None:
            session.delete(membership)
        session.flush()
        _hand_over(session, group)


def _hand_over(session: Session, group: Group) -> None:
    heir = session.scalar(
        select(GroupMember.user_id)
        .where(GroupMember.group_id == group.id)
        .order_by(GroupMember.joined_at, GroupMember.user_id)
        .limit(1)
    )
    if heir is None:
        session.delete(group)
    else:
        group.owner_id = heir
    session.flush()


def _owned(session: Session, me: uuid.UUID, group_id: uuid.UUID) -> Group:
    group = _locked(session, group_id)
    if group is None or session.get(GroupMember, (group_id, me)) is None:
        raise GroupNotFoundError
    if group.owner_id != me:
        raise GroupOwnerOnlyError
    return group


def _locked(session: Session, group_id: uuid.UUID) -> Group | None:
    return session.scalar(
        select(Group)
        .where(Group.id == group_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def _by_code(session: Session, raw_code: str, *, lock: bool) -> Group:
    query = select(Group).where(Group.invite_code == normalize_invite_code(raw_code))
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    group = session.scalar(query)
    if group is None:
        raise InviteNotFoundError
    return group


def _member_count(session: Session, group_id: uuid.UUID) -> int:
    return int(
        session.scalar(
            select(func.count()).select_from(GroupMember).where(GroupMember.group_id == group_id)
        )
        or 0
    )


def _owned_count(session: Session, me: uuid.UUID) -> int:
    return int(
        session.scalar(select(func.count()).select_from(Group).where(Group.owner_id == me)) or 0
    )


def _valid_name(raw: str) -> str:
    name = normalize_group_name(raw)
    if name is None:
        raise InvalidGroupNameError(CURRENT_SOCIAL.group_name_min, CURRENT_SOCIAL.group_name_max)
    return name
