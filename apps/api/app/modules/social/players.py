"""Perfil competitivo de cualquier jugador (ADR 0011).

Visibilidad («mixta», decidida el 2026-12-05):
- Cualquiera (salvo bloqueo en cualquier sentido) ve nivel, puntos, puesto, de dónde salen los
  puntos del mes (reto, semana, mejor marca validada, puesto y puntos) y los récords: es lo que
  hay que batir, y ya es la información del ranking.
- También públicos: el historial de temporadas cerradas (clasificación congelada) y la racha de
  semanas de Liga, porque se derivan de los mismos puntos validados.
- Lo que juega esta semana (intentos usados, pendientes de revisión) solo lo ve su círculo: él
  mismo, sus amigos y sus compañeros de grupo. Una solicitud de amistad no basta.
- `user_id` solo se publica si hay relación (hace falta para aceptar, quitar o bloquear).

Nunca vídeos ni intentos sueltos. Solo lectura: nada de esto concede puntos (R18).
"""

import uuid
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.modules.economy.achievements import league_streak
from app.modules.economy.levels import level_for
from app.modules.economy.models import Wallet
from app.modules.economy.service import list_records
from app.modules.participations.models import Participation, state_of
from app.modules.participations.week import league_week
from app.modules.profiles.models import Profile
from app.modules.profiles.policy import normalize_username
from app.modules.ranking.service import (
    challenge_ref,
    circle_ranking,
    season_breakdown,
    season_history,
    season_position,
)
from app.modules.social.circle import (
    blocked_between,
    group_mates_of,
    relationship,
)
from app.modules.social.errors import UserNotFoundError
from app.modules.social.schemas import (
    InPlayItem,
    LeagueStreakResponse,
    PlayerProfile,
    PlayerRelationship,
    PlayerSummary,
)

CIRCLE_RELATIONSHIPS: frozenset[PlayerRelationship] = frozenset({"me", "friend", "group_mate"})


def find_player(
    session: Session, *, user_id: uuid.UUID | None = None, username: str | None = None
) -> Profile:
    """Perfil por id o por nombre de usuario (sin distinguir mayúsculas).

    Raises:
        UserNotFoundError: no existe.
    """
    if user_id is not None:
        profile = session.get(Profile, user_id)
    else:
        profile = session.scalar(
            select(Profile).where(Profile.username == normalize_username(username or ""))
        )
    if profile is None:
        raise UserNotFoundError
    return profile


def player_relationship(session: Session, me: uuid.UUID, other: uuid.UUID) -> PlayerRelationship:
    if me == other:
        return "me"
    link = relationship(session, me, other)
    if link == "friend":
        return "friend"
    if other in group_mates_of(session, [me])[me]:
        return "group_mate"
    return link or "none"


def player_profile(
    session: Session,
    me: uuid.UUID,
    target: Profile,
    *,
    season_id: str,
    now: datetime,
    business_timezone: ZoneInfo,
) -> PlayerProfile:
    """Perfil competitivo de `target` visto por `me`.

    Raises:
        UserNotFoundError: hay un bloqueo entre ambos (no se revela).
    """
    if target.id != me and blocked_between(session, me, target.id):
        raise UserNotFoundError
    link = player_relationship(session, me, target.id)
    xp = session.scalar(select(Wallet.xp).where(Wallet.user_id == target.id)) or 0
    season = circle_ranking(session, season_id, [target.id])
    all_time = circle_ranking(session, None, [target.id])
    week_start = league_week(now, business_timezone).start
    return PlayerProfile(
        user=PlayerSummary(
            user_id=target.id if link != "none" else None,
            username=target.username,
            display_name=target.display_name,
            avatar_url=target.avatar_url,
        ),
        relationship=link,
        level=level_for(xp),
        season_id=season_id,
        season_points=season[0].points if season else 0,
        season_rank=season_position(session, target.id, season_id),
        all_time_points=all_time[0].points if all_time else 0,
        season_scores=season_breakdown(session, target.id, season_id),
        league_week_start=week_start,
        in_play=(
            in_play(session, target.id, week_start, now) if link in CIRCLE_RELATIONSHIPS else None
        ),
        records=list_records(session, target.id).items,
        season_history=season_history(session, target.id),
        streak=_streak(session, target.id, week_start),
    )


def _streak(session: Session, user_id: uuid.UUID, week_start: date) -> LeagueStreakResponse:
    streak = league_streak(session, user_id, current_week=week_start)
    return LeagueStreakResponse(current_weeks=streak.current, best_weeks=streak.best)


def in_play(
    session: Session, user_id: uuid.UUID, week_start: date, now: datetime
) -> list[InPlayItem]:
    """Retos de Liga de esta semana (en cualquier estado) y Libres aún activos."""
    participations = session.scalars(
        select(Participation)
        .where(
            Participation.user_id == user_id,
            or_(
                Participation.league_week_start == week_start,
                (Participation.mode == "free") & Participation.completed_at.is_(None),
            ),
        )
        .options(
            selectinload(Participation.challenge),
            selectinload(Participation.attempts),
            selectinload(Participation.score),
        )
        .order_by(Participation.mode, Participation.slot, Participation.created_at)
    )
    items: list[InPlayItem] = []
    for participation in participations:
        state = state_of(participation, now)
        if participation.mode == "free" and state != "active":
            continue
        score = participation.score
        items.append(
            InPlayItem(
                challenge=challenge_ref(participation.challenge),
                mode="league" if participation.mode == "league" else "free",
                state=state,
                attempts_used=len(participation.attempts),
                max_attempts=participation.max_attempts,
                pending_validation=sum(
                    1
                    for attempt in participation.attempts
                    if attempt.validation_status == "pending"
                ),
                best_result=participation.best_result,
                league_rank=score.rank if score else None,
                league_field_size=score.field_size if score else None,
                league_points=score.points if score else None,
                closes_at=participation.closes_at,
            )
        )
    return items
