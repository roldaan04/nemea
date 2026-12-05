"""Endpoints de temporadas y rankings (Fase 5). Solo lectura: los puntos los decide el backend."""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.modules.challenges.errors import ChallengeNotFoundError
from app.modules.challenges.models import Challenge
from app.modules.participations.week import league_week
from app.modules.ranking import service
from app.modules.ranking.errors import InvalidLeagueWeekError
from app.modules.ranking.schemas import (
    ChallengeLeaders,
    ChallengeRankingEntry,
    ChallengeRankingResponse,
    RankingEntry,
    RankingResponse,
    SeasonResponse,
    WeekLeadersResponse,
)
from app.modules.ranking.seasons import SeasonWindow, current_season, season_by_id

router = APIRouter(tags=["ranking"])
DbSession = Annotated[Session, Depends(get_db)]

SEASON_ID_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
RANKING_DEFAULT_LIMIT = 50
RANKING_MAX_LIMIT = 100


def get_now() -> datetime:
    return datetime.now(UTC)


def get_business_timezone(request: Request) -> ZoneInfo:
    return ZoneInfo(request.app.state.settings.business_timezone)


Now = Annotated[datetime, Depends(get_now)]
BusinessTimezone = Annotated[ZoneInfo, Depends(get_business_timezone)]
Limit = Annotated[int, Query(ge=1, le=RANKING_MAX_LIMIT)]


@router.get(
    "/seasons/current",
    summary="Temporada actual",
    description="La del mes en curso; el día 1 sigue siendo la anterior (margen para validar).",
    response_model=SeasonResponse,
    responses=error_responses(401),
)
def get_current_season(_user: CurrentUser, now: Now, tz: BusinessTimezone) -> SeasonResponse:
    return season_response(current_season(now, tz), now)


@router.get(
    "/rankings/season",
    summary="Ranking mensual",
    description="Clasificación de una temporada por puntos de Liga (R19). Sin `season`, la "
    "actual. Cerrada, devuelve la clasificación congelada.",
    response_model=RankingResponse,
    responses=error_responses(401, 422),
)
def get_season_ranking(
    *,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
    season: Annotated[str | None, Query(pattern=SEASON_ID_PATTERN)] = None,
    limit: Limit = RANKING_DEFAULT_LIMIT,
) -> RankingResponse:
    window = current_season(now, tz) if season is None else season_by_id(season, tz)
    top, total, by_user = service.season_ranking(session, window.id, limit=limit)
    return ranking_response(season_response(window, now), top, total, by_user, user.id)


@router.get(
    "/rankings/all-time",
    summary="Ranking histórico",
    description="Suma de los puntos de Liga de todas las temporadas (R19).",
    response_model=RankingResponse,
    responses=error_responses(401, 422),
)
def get_all_time_ranking(
    *, user: CurrentUser, session: DbSession, limit: Limit = RANKING_DEFAULT_LIMIT
) -> RankingResponse:
    top, total, by_user = service.all_time_ranking(session, limit=limit)
    return ranking_response(None, top, total, by_user, user.id)


@router.get(
    "/rankings/challenges/leaders",
    summary="Líderes de la semana en cada reto de Liga",
    description="Para cada reto de Liga publicado: quién va primero en la semana (empatados "
    "incluidos), cuántos tienen marca validada y tu fila (ADR 0011). Sin `week`, la semana en "
    "curso.",
    response_model=WeekLeadersResponse,
    responses=error_responses(401, 422),
)
def get_week_leaders(
    *,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
    week: Annotated[date | None, Query(description="Lunes de la semana (AAAA-MM-DD)")] = None,
) -> WeekLeadersResponse:
    current = league_week(now, tz).start
    week_start = resolve_week(week, current)
    items = []
    for challenge, rows in service.week_leaderboards(session, week_start):
        mine = next((row for row in rows if row.user_id == user.id), None)
        items.append(
            ChallengeLeaders(
                challenge=service.challenge_ref(challenge),
                leaders=[challenge_entry(row, user.id) for row in rows if row.rank == 1],
                total_players=len(rows),
                me=challenge_entry(mine, user.id) if mine is not None else None,
            )
        )
    return WeekLeadersResponse(
        week_start=week_start, is_current_week=week_start == current, items=items
    )


@router.get(
    "/rankings/challenges/{challenge_id}",
    summary="Ranking de un reto en una semana de Liga",
    description="Clasificación del grupo que reparte los puntos (R21): reto + semana de Liga, con "
    "la mejor marca validada de cada jugador y sus puntos (ADR 0011). Sin `week`, la semana en "
    "curso. Solo retos de Liga.",
    response_model=ChallengeRankingResponse,
    responses=error_responses(401, 404, 422),
)
def get_challenge_ranking(
    *,
    challenge_id: uuid.UUID,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
    week: Annotated[date | None, Query(description="Lunes de la semana (AAAA-MM-DD)")] = None,
    limit: Limit = RANKING_DEFAULT_LIMIT,
) -> ChallengeRankingResponse:
    challenge = session.get(Challenge, challenge_id)
    if challenge is None or not challenge.league_eligible:
        raise ChallengeNotFoundError
    current = league_week(now, tz).start
    week_start = resolve_week(week, current)
    rows = service.challenge_week_ranking(session, challenge_id, week_start)
    mine = next((row for row in rows if row.user_id == user.id), None)
    return ChallengeRankingResponse(
        challenge=service.challenge_ref(challenge),
        week_start=week_start,
        is_current_week=week_start == current,
        previous_week=week_start - timedelta(days=7),
        next_week=None if week_start == current else week_start + timedelta(days=7),
        entries=[challenge_entry(row, user.id) for row in rows[:limit]],
        total_players=len(rows),
        me=challenge_entry(mine, user.id) if mine is not None else None,
    )


def resolve_week(week: date | None, current: date) -> date:
    """La semana pedida (lunes, no futura) o la en curso. 422 si no vale."""
    week_start = current if week is None else week
    if week_start.weekday() != 0 or week_start > current:
        raise InvalidLeagueWeekError
    return week_start


def challenge_entry(row: service.ChallengeRankingRow, me_id: uuid.UUID) -> ChallengeRankingEntry:
    return ChallengeRankingEntry(
        rank=row.rank,
        username=row.username,
        display_name=row.display_name,
        avatar_url=row.avatar_url,
        best_result=row.best_result,
        points=row.points,
        is_me=row.user_id == me_id,
    )


def season_response(window: SeasonWindow, now: datetime) -> SeasonResponse:
    if now < window.ends_at:
        status = "open"
    elif now < window.freezes_at:
        status = "validating"
    else:
        status = "closed"
    return SeasonResponse(
        id=window.id,
        starts_at=window.starts_at,
        ends_at=window.ends_at,
        freezes_at=window.freezes_at,
        status=status,
    )


def ranking_response(
    season: SeasonResponse | None,
    top: list[service.RankingRow],
    total: int,
    by_user: dict[uuid.UUID, service.RankingRow],
    me_id: uuid.UUID,
) -> RankingResponse:
    mine = by_user.get(me_id)
    ahead = service.row_ahead(by_user.values(), mine) if mine is not None else None
    return RankingResponse(
        season=season,
        entries=[ranking_entry(row, me_id) for row in top],
        total_players=total,
        me=ranking_entry(mine, me_id) if mine is not None else None,
        ahead=ranking_entry(ahead, me_id) if ahead is not None else None,
    )


def ranking_entry(row: service.RankingRow, me_id: uuid.UUID) -> RankingEntry:
    return RankingEntry(
        rank=row.rank,
        username=row.username,
        display_name=row.display_name,
        avatar_url=row.avatar_url,
        points=row.points,
        participations=row.participations,
        is_me=row.user_id == me_id,
    )
