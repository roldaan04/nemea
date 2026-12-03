"""Lo que se ve de los amigos y de los grupos: perfil competitivo y rankings de círculo (R19).

Mismos puntos de Liga que el ranking global; un círculo solo cambia quién aparece y el puesto
relativo. Nada de esto concede puntos (R18).
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.economy.levels import level_for
from app.modules.economy.models import Wallet
from app.modules.economy.service import list_records
from app.modules.profiles.models import Profile
from app.modules.ranking.service import RankingRow, circle_ranking
from app.modules.social.circle import friend_ids, relationship
from app.modules.social.errors import NotFriendsError
from app.modules.social.friends import summary
from app.modules.social.groups import member_ids, require_membership
from app.modules.social.schemas import FriendProfile


def friend_profile(
    session: Session, me: uuid.UUID, friend_id: uuid.UUID, *, season_id: str
) -> FriendProfile:
    """Perfil competitivo de un amigo o de quien te ha pedido amistad (nunca vídeos).

    Ver el perfil de quien te lo pide te ayuda a decidir si aceptas; quien pide ya ha elegido
    mostrarse. Una solicitud que TÚ has enviado no da acceso.

    Raises:
        NotFriendsError: ni sois amigos ni te ha pedido amistad (también si no existe).
    """
    link = relationship(session, me, friend_id)
    if link is None:
        raise NotFriendsError
    profile = session.get(Profile, friend_id)
    if profile is None:
        raise NotFriendsError
    xp = session.scalar(select(Wallet.xp).where(Wallet.user_id == friend_id)) or 0
    season = circle_ranking(session, season_id, [friend_id])
    all_time = circle_ranking(session, None, [friend_id])
    return FriendProfile(
        user=summary(profile),
        relationship=link,
        level=level_for(xp),
        season_id=season_id,
        season_points=season[0].points if season else 0,
        all_time_points=all_time[0].points if all_time else 0,
        records=list_records(session, friend_id).items,
    )


def friends_ranking(session: Session, me: uuid.UUID, season_id: str | None) -> list[RankingRow]:
    """Tú y tus amigos, con 0 puntos incluidos."""
    return circle_ranking(session, season_id, {me, *friend_ids(session, me)})


def group_ranking(
    session: Session, me: uuid.UUID, group_id: uuid.UUID, season_id: str | None
) -> list[RankingRow]:
    """Todos los miembros del grupo. Raises: GroupNotFoundError si no eres miembro."""
    require_membership(session, me, group_id)
    return circle_ranking(session, season_id, member_ids(session, group_id))
