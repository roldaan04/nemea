"""Amistades mutuas con solicitud, invitaciones personales y bloqueos (Fase 7, ADR 0008).

- Una solicitud se envía por nombre de usuario EXACTO (no hay buscador: menos acoso y menos
  enumeración) o se salta abriendo el enlace de invitación del otro.
- Si B ya había pedido amistad a A, que A se la pida a B la acepta (no quedan dos solicitudes).
- Un bloqueo, en cualquier sentido, impide solicitudes, invitaciones y avisos, y borra la
  amistad. A quien está bloqueado se le responde como si el usuario no existiera.

Concurrencia: cada operación toma el cerrojo de la PAREJA (`lock_pair`) y solo toca su fila, así
dos solicitudes cruzadas simultáneas acaban en una amistad aceptada y no en un error.
"""

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, case, delete, or_, select
from sqlalchemy.orm import Session

from app.core.locks import lock_pair, lock_user
from app.modules.economy.levels import level_for
from app.modules.economy.models import Wallet
from app.modules.notifications import events
from app.modules.profiles.models import Profile
from app.modules.profiles.policy import normalize_username
from app.modules.social.circle import blocked_between, ordered_pair
from app.modules.social.codes import free_invite_code
from app.modules.social.errors import (
    AlreadyFriendsError,
    CannotBefriendYourselfError,
    FriendRequestNotFoundError,
    InviteNotFoundError,
    UserNotFoundError,
)
from app.modules.social.models import FriendInvite, Friendship, UserBlock
from app.modules.social.policy import normalize_invite_code
from app.modules.social.schemas import (
    BlockedUser,
    BlockList,
    FriendItem,
    FriendList,
    FriendRequestItem,
    FriendRequests,
    FriendshipResult,
    InviteCode,
    UserSummary,
)

FRIEND_INVITE_PATH = "/invite/{code}"


def summary(profile: Profile) -> UserSummary:
    return UserSummary(
        user_id=profile.id,
        username=profile.username,
        display_name=profile.display_name,
        avatar_url=profile.avatar_url,
    )


def send_request(
    session: Session, me: uuid.UUID, username: str, *, now: datetime
) -> FriendshipResult:
    """Pide amistad a `username` (o la acepta si el otro ya la había pedido). Hace commit.

    Raises:
        UserNotFoundError: no existe o hay un bloqueo entre ambos.
        CannotBefriendYourselfError, AlreadyFriendsError.
    """
    target = session.scalar(select(Profile).where(Profile.username == normalize_username(username)))
    if target is None:
        raise UserNotFoundError
    if target.id == me:
        raise CannotBefriendYourselfError
    lock_pair(session, me, target.id)
    if blocked_between(session, me, target.id):
        raise UserNotFoundError
    friendship = _get(session, me, target.id)
    if friendship is not None and friendship.status == "accepted":
        raise AlreadyFriendsError
    actor = _profile(session, me)
    if friendship is not None and friendship.requested_by == target.id:
        _accept(friendship, now)
        events.notify(
            session, target.id, events.friend_accepted(actor.username, me), actor_id=me, now=now
        )
        session.commit()
        return FriendshipResult(status="accepted", user=summary(target))
    if friendship is None:
        low, high = ordered_pair(me, target.id)
        session.add(
            Friendship(
                user_low=low, user_high=high, status="pending", requested_by=me, created_at=now
            )
        )
        events.notify(
            session, target.id, events.friend_request(actor.username), actor_id=me, now=now
        )
        session.commit()
    return FriendshipResult(status="pending", user=summary(target))


def accept_request(
    session: Session, me: uuid.UUID, requester_id: uuid.UUID, *, now: datetime
) -> FriendshipResult:
    """Acepta la solicitud que `requester_id` te envió. Idempotente. Hace commit.

    Raises:
        FriendRequestNotFoundError: no hay solicitud suya hacia ti (o te ha bloqueado).
    """
    lock_pair(session, me, requester_id)
    friendship = _get(session, me, requester_id)
    if friendship is None or friendship.requested_by != requester_id:
        raise FriendRequestNotFoundError
    requester = _profile(session, requester_id)
    if friendship.status == "pending":
        _accept(friendship, now)
        actor = _profile(session, me)
        events.notify(
            session, requester_id, events.friend_accepted(actor.username, me), actor_id=me, now=now
        )
        session.commit()
    return FriendshipResult(status="accepted", user=summary(requester))


def drop_request(session: Session, me: uuid.UUID, other_id: uuid.UUID) -> None:
    """Rechaza (si te la enviaron) o cancela (si la enviaste) una solicitud pendiente.

    Raises:
        FriendRequestNotFoundError: no hay solicitud pendiente entre ambos.
    """
    lock_pair(session, me, other_id)
    friendship = _get(session, me, other_id)
    if friendship is None or friendship.status != "pending":
        raise FriendRequestNotFoundError
    session.delete(friendship)
    session.commit()


def remove_friend(session: Session, me: uuid.UUID, other_id: uuid.UUID) -> None:
    """Deja de ser amigo de `other_id`. Idempotente (no revela si lo erais)."""
    lock_pair(session, me, other_id)
    friendship = _get(session, me, other_id)
    if friendship is not None and friendship.status == "accepted":
        session.delete(friendship)
    session.commit()


def list_friends(session: Session, me: uuid.UUID) -> FriendList:
    """Tus amigos, por nombre de usuario, con su nivel."""
    other = _other_side(me)
    rows = session.execute(
        select(Profile, Friendship.accepted_at, Wallet.xp)
        .join(Friendship, Profile.id == other)
        .outerjoin(Wallet, Wallet.user_id == Profile.id)
        .where(Friendship.status == "accepted", _involves(me))
        .order_by(Profile.username)
    ).all()
    return FriendList(
        items=[
            FriendItem(user=summary(p), level=level_for(xp or 0), since=accepted_at or p.created_at)
            for p, accepted_at, xp in rows
        ]
    )


def list_requests(session: Session, me: uuid.UUID) -> FriendRequests:
    """Solicitudes pendientes recibidas y enviadas, las más recientes primero."""
    rows = session.execute(
        select(Profile, Friendship)
        .join(Friendship, Profile.id == _other_side(me))
        .where(Friendship.status == "pending", _involves(me))
        .order_by(Friendship.created_at.desc())
    ).all()
    incoming: list[FriendRequestItem] = []
    outgoing: list[FriendRequestItem] = []
    for profile, friendship in rows:
        item = FriendRequestItem(user=summary(profile), created_at=friendship.created_at)
        (outgoing if friendship.requested_by == me else incoming).append(item)
    return FriendRequests(incoming=incoming, outgoing=outgoing)


def get_invite(session: Session, me: uuid.UUID, *, now: datetime) -> InviteCode:
    """Tu código personal de invitación (se crea la primera vez). Hace commit si lo crea."""
    invite = session.get(FriendInvite, me)
    if invite is None:
        lock_user(session, me)  # dos primeras aperturas simultáneas: una crea, la otra lo ve
        invite = session.get(FriendInvite, me, populate_existing=True)
    if invite is None:
        invite = FriendInvite(user_id=me, code=free_invite_code(session), created_at=now)
        session.add(invite)
        session.commit()
    return _invite(invite.code)


def rotate_invite(session: Session, me: uuid.UUID, *, now: datetime) -> InviteCode:
    """Nuevo código: el anterior deja de funcionar. Hace commit."""
    lock_user(session, me)
    invite = session.get(FriendInvite, me, populate_existing=True)
    code = free_invite_code(session)
    if invite is None:
        session.add(FriendInvite(user_id=me, code=code, created_at=now))
    else:
        invite.code = code
        invite.created_at = now
    session.commit()
    return _invite(code)


def accept_invite(
    session: Session, me: uuid.UUID, raw_code: str, *, now: datetime
) -> FriendshipResult:
    """Abre la invitación de otro: amistad aceptada directamente (él la compartió, tú la abres).

    Raises:
        InviteNotFoundError: código inexistente, regenerado o con un bloqueo entre ambos.
        CannotBefriendYourselfError: es tu propio código.
    """
    owner_id = session.scalar(
        select(FriendInvite.user_id).where(FriendInvite.code == normalize_invite_code(raw_code))
    )
    if owner_id is None:
        raise InviteNotFoundError
    if owner_id == me:
        raise CannotBefriendYourselfError
    lock_pair(session, me, owner_id)
    if blocked_between(session, me, owner_id):
        raise InviteNotFoundError
    owner = _profile(session, owner_id)
    friendship = _get(session, me, owner_id)
    if friendship is not None and friendship.status == "accepted":
        return FriendshipResult(status="accepted", user=summary(owner))
    if friendship is None:
        low, high = ordered_pair(me, owner_id)
        friendship = Friendship(
            user_low=low, user_high=high, status="pending", requested_by=owner_id, created_at=now
        )
        session.add(friendship)
    _accept(friendship, now)
    actor = _profile(session, me)
    events.notify(
        session, owner_id, events.friend_accepted(actor.username, me), actor_id=me, now=now
    )
    session.commit()
    return FriendshipResult(status="accepted", user=summary(owner))


def block(session: Session, me: uuid.UUID, other_id: uuid.UUID, *, now: datetime) -> None:
    """Bloquea a `other_id`: borra amistad o solicitud entre ambos. Idempotente. Hace commit.

    Raises:
        UserNotFoundError: no existe. CannotBefriendYourselfError: eres tú.
    """
    if other_id == me:
        raise CannotBefriendYourselfError
    if session.get(Profile, other_id) is None:
        raise UserNotFoundError
    lock_pair(session, me, other_id)
    if session.get(UserBlock, (me, other_id)) is None:
        session.add(UserBlock(blocker_id=me, blocked_id=other_id, created_at=now))
    low, high = ordered_pair(me, other_id)
    session.execute(
        delete(Friendship).where(Friendship.user_low == low, Friendship.user_high == high)
    )
    session.commit()


def unblock(session: Session, me: uuid.UUID, other_id: uuid.UUID) -> None:
    """Quita el bloqueo (no restaura la amistad). Idempotente."""
    session.execute(
        delete(UserBlock).where(UserBlock.blocker_id == me, UserBlock.blocked_id == other_id)
    )
    session.commit()


def list_blocks(session: Session, me: uuid.UUID) -> BlockList:
    rows = session.execute(
        select(Profile, UserBlock.created_at)
        .join(UserBlock, UserBlock.blocked_id == Profile.id)
        .where(UserBlock.blocker_id == me)
        .order_by(UserBlock.created_at.desc())
    ).all()
    return BlockList(items=[BlockedUser(user=summary(p), blocked_at=at) for p, at in rows])


def _get(session: Session, a: uuid.UUID, b: uuid.UUID) -> Friendship | None:
    return session.get(Friendship, ordered_pair(a, b), populate_existing=True)


def _accept(friendship: Friendship, now: datetime) -> None:
    friendship.status = "accepted"
    friendship.accepted_at = now


def _profile(session: Session, user_id: uuid.UUID) -> Profile:
    profile = session.get(Profile, user_id)
    if profile is None:
        raise UserNotFoundError
    return profile


def _involves(me: uuid.UUID) -> ColumnElement[bool]:
    return or_(Friendship.user_low == me, Friendship.user_high == me)


def _other_side(me: uuid.UUID) -> ColumnElement[uuid.UUID]:
    return case((Friendship.user_low == me, Friendship.user_high), else_=Friendship.user_low)


def _invite(code: str) -> InviteCode:
    return InviteCode(code=code, path=FRIEND_INVITE_PATH.format(code=code))
