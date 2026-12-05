"""Puntos de Liga, temporadas y rankings (Fase 5, ADR 0006).

Puntos (R21, decisiones #4–#6):
- Grupo = participaciones de Liga del mismo reto y la misma semana con algún intento validado
  (`best_result`). `recompute_group` puntúa a todo el grupo cada vez que se valida a alguien.
- Cada cambio de puntos queda en el libro inmutable (`ledger_entries`) y en la proyección
  `participation_scores`, en la misma transacción (CLAUDE.md, regla 4).
- Una participación cuenta para la temporada en la que se creó. Si esa temporada ya está
  congelada, sus puntos no cambian (y si no tenía, no los gana): R20, decisión #12.

Orden de bloqueo: quien llama ya tiene el cerrojo de usuario del autor; aquí se toma después el
cerrojo del grupo (espacio 1002). Nunca se toma un cerrojo de usuario con el de grupo tomado, así
que no hay ciclos.
"""

import uuid
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import Select, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.economy import achievements
from app.modules.economy.ledger import Ledger
from app.modules.economy.rewards import apply_league_rewards, reward_season_end
from app.modules.participations.models import Participation
from app.modules.profiles.models import Profile
from app.modules.ranking.models import LedgerEntry, ParticipationScore, Season, SeasonStanding
from app.modules.ranking.schemas import ChallengeRef, ScoreItem, SeasonHistoryItem
from app.modules.ranking.scoring import CURRENT_TABLE, competition_ranks, score_for
from app.modules.ranking.seasons import SeasonWindow, season_of

logger = structlog.get_logger(__name__)

_GROUP_LOCK_NAMESPACE = 1002
_SEASON_LOCK_NAMESPACE = 1003
LEDGER_REASON_LEAGUE_SCORE = "league_score"


class SeasonNotFrozenError(Exception):
    """Una temporada no se cierra antes de congelarse (día 2 a las 00:00)."""


def recompute_group(
    session: Session,
    challenge_id: uuid.UUID,
    week_start: date,
    *,
    now: datetime,
    business_timezone: ZoneInfo,
    ledger: Ledger,
) -> set[uuid.UUID]:
    """Puntúa el grupo (reto, semana) y asienta los cambios. No hace commit ni `flush` del libro.

    Desde la Fase 6 ajusta también los diamantes y la XP por puesto (`apply_league_rewards`) de
    quien no tiene la temporada congelada; esos asientos quedan en `ledger`.

    Idempotente: si nada cambia, no escribe nada. Devuelve los usuarios del podio actual (para
    evaluar el logro «Primer podio»).
    """
    session.execute(
        text("SELECT pg_advisory_xact_lock(:ns, hashtext(:key))"),
        {"ns": _GROUP_LOCK_NAMESPACE, "key": f"{challenge_id}:{week_start}"},
    )
    group = list(
        session.scalars(
            select(Participation)
            .where(
                Participation.mode == "league",
                Participation.challenge_id == challenge_id,
                Participation.league_week_start == week_start,
                Participation.best_result.is_not(None),
            )
            .order_by(Participation.id)
            .execution_options(populate_existing=True)
        )
    )
    if not group:
        return set()
    higher = group[0].better == "higher"
    ranks = competition_ranks([p.best_result or 0 for p in group], higher_is_better=higher)
    field_size = len(group)
    existing = {
        score.participation_id: score
        for score in session.scalars(
            select(ParticipationScore).where(
                ParticipationScore.participation_id.in_([p.id for p in group])
            )
        )
    }
    for participation, rank in zip(group, ranks, strict=True):
        window = season_of(participation.created_at, business_timezone)
        if window.is_frozen(now):
            continue
        _ensure_season(session, window)
        _apply_score(
            session,
            participation,
            existing.get(participation.id),
            window,
            rank=rank,
            field_size=field_size,
            now=now,
        )
        apply_league_rewards(
            session,
            ledger,
            participation,
            points=score_for(rank, field_size),
            rank=rank,
            field_size=field_size,
            now=now,
        )
    return {
        participation.user_id
        for participation, rank in zip(group, ranks, strict=True)
        if rank <= achievements.PODIUM_RANK
    }


def close_season(session: Session, season_id: str, *, now: datetime) -> int:
    """Congela la clasificación final de una temporada (idempotente). Hace commit.

    Devuelve el número de jugadores clasificados.

    Raises:
        SeasonNotFrozenError: si la temporada aún no está congelada.
        LookupError: si la temporada no existe (nadie puntuó en ella).
    """
    session.execute(
        text("SELECT pg_advisory_xact_lock(:ns, hashtext(:key))"),
        {"ns": _SEASON_LOCK_NAMESPACE, "key": season_id},
    )
    season = session.get(Season, season_id, populate_existing=True)
    if season is None:
        raise LookupError(season_id)
    if now < season.freezes_at:
        raise SeasonNotFrozenError(season_id)
    if season.closed_at is not None:
        return int(
            session.scalar(
                select(func.count())
                .select_from(SeasonStanding)
                .where(SeasonStanding.season_id == season_id)
            )
            or 0
        )
    rows = session.execute(
        select(
            ParticipationScore.user_id,
            func.sum(ParticipationScore.points).label("points"),
            func.count().label("participations"),
        )
        .where(ParticipationScore.season_id == season_id)
        .group_by(ParticipationScore.user_id)
    ).all()
    ranks = competition_ranks([int(row.points) for row in rows], higher_is_better=True)
    for row, rank in zip(rows, ranks, strict=True):
        session.add(
            SeasonStanding(
                season_id=season_id,
                user_id=row.user_id,
                rank=rank,
                points=int(row.points),
                participations=int(row.participations),
            )
        )
    season.closed_at = now
    # Fase 6: XP de fin de temporada y «Ganador de temporada» (R20, R22, R25).
    ledger = Ledger()
    reward_season_end(
        session,
        ledger,
        season_id,
        [(row.user_id, rank) for row, rank in zip(rows, ranks, strict=True)],
        now=now,
    )
    ledger.flush(session, now=now)
    winners = [row.user_id for row, rank in zip(rows, ranks, strict=True) if rank == 1]
    achievements.evaluate(session, ledger, winners, now=now)
    session.commit()
    logger.info("season_closed", season_id=season_id, players=len(rows))
    return len(rows)


def closable_seasons(session: Session, *, now: datetime) -> list[str]:
    """Temporadas congeladas que aún no tienen clasificación final."""
    return list(
        session.scalars(
            select(Season.id)
            .where(Season.closed_at.is_(None), Season.freezes_at <= now)
            .order_by(Season.id)
        )
    )


@dataclass(frozen=True, slots=True)
class RankingRow:
    user_id: uuid.UUID
    username: str
    display_name: str
    avatar_url: str | None
    rank: int
    points: int
    participations: int


def season_ranking(
    session: Session, season_id: str, *, limit: int
) -> tuple[list[RankingRow], int, dict[uuid.UUID, RankingRow]]:
    """Clasificación de una temporada: la congelada si está cerrada; si no, la viva.

    Devuelve (primeros `limit`, total de jugadores, índice completo por usuario).
    """
    season = session.get(Season, season_id)
    if season is not None and season.closed_at is not None:
        rows = [
            RankingRow(
                user_id=r.user_id,
                username=r.username,
                display_name=r.display_name,
                avatar_url=r.avatar_url,
                rank=r.rank,
                points=r.points,
                participations=r.participations,
            )
            for r in session.execute(
                select(
                    SeasonStanding.user_id,
                    Profile.username,
                    Profile.display_name,
                    Profile.avatar_url,
                    SeasonStanding.rank,
                    SeasonStanding.points,
                    SeasonStanding.participations,
                )
                .join(Profile, Profile.id == SeasonStanding.user_id)
                .where(SeasonStanding.season_id == season_id)
                .order_by(SeasonStanding.rank, Profile.username)
            )
        ]
    else:
        rows = _live_rows(session, season_id)
    return rows[:limit], len(rows), {row.user_id: row for row in rows}


def all_time_ranking(
    session: Session, *, limit: int
) -> tuple[list[RankingRow], int, dict[uuid.UUID, RankingRow]]:
    """Clasificación histórica (R19): suma de todos los puntos de Liga de todas las temporadas."""
    rows = _live_rows(session, None)
    return rows[:limit], len(rows), {row.user_id: row for row in rows}


def circle_ranking(
    session: Session, season_id: str | None, user_ids: Collection[uuid.UUID]
) -> list[RankingRow]:
    """Clasificación de un círculo cerrado (amigos o grupo, Fase 7): los mismos puntos de Liga
    (R19), con puestos de competición recalculados dentro del círculo.

    Incluye a los miembros con 0 puntos (en un grupo todos se ven). `season_id` nulo = histórico;
    una temporada cerrada usa su clasificación congelada.
    """
    ids = list(user_ids)
    if not ids:
        return []
    season = session.get(Season, season_id) if season_id is not None else None
    if season is not None and season.closed_at is not None:
        totals = (
            select(
                SeasonStanding.user_id,
                SeasonStanding.points.label("points"),
                SeasonStanding.participations.label("participations"),
            )
            .where(SeasonStanding.season_id == season_id, SeasonStanding.user_id.in_(ids))
            .subquery()
        )
    else:
        live = select(
            ParticipationScore.user_id,
            func.sum(ParticipationScore.points).label("points"),
            func.count().label("participations"),
        ).where(ParticipationScore.user_id.in_(ids))
        if season_id is not None:
            live = live.where(ParticipationScore.season_id == season_id)
        totals = live.group_by(ParticipationScore.user_id).subquery()
    points = func.coalesce(totals.c.points, 0)
    rows = session.execute(
        select(
            Profile.id,
            Profile.username,
            Profile.display_name,
            Profile.avatar_url,
            points.label("points"),
            func.coalesce(totals.c.participations, 0).label("participations"),
        )
        .outerjoin(totals, totals.c.user_id == Profile.id)
        .where(Profile.id.in_(ids))
        .order_by(points.desc(), Profile.username)
    ).all()
    ranks = competition_ranks([int(r.points) for r in rows], higher_is_better=True)
    return [
        RankingRow(
            user_id=r.id,
            username=r.username,
            display_name=r.display_name,
            avatar_url=r.avatar_url,
            rank=rank,
            points=int(r.points),
            participations=int(r.participations),
        )
        for r, rank in zip(rows, ranks, strict=True)
    ]


def season_closed_at(session: Session, season_id: str) -> datetime | None:
    season = session.get(Season, season_id)
    return season.closed_at if season is not None else None


def challenge_ref(challenge: Challenge) -> ChallengeRef:
    return ChallengeRef(
        id=challenge.id,
        slug=challenge.slug,
        title=challenge.title,
        unit_label=challenge.unit_label,
        metric_kind=challenge.metric_kind or "count",
        better="lower" if challenge.better == "lower" else "higher",
    )


@dataclass(frozen=True, slots=True)
class ChallengeRankingRow:
    user_id: uuid.UUID
    username: str
    display_name: str
    avatar_url: str | None
    rank: int
    best_result: int
    points: int | None


def challenge_week_ranking(
    session: Session, challenge_id: uuid.UUID, week_start: date
) -> list[ChallengeRankingRow]:
    """Clasificación de un reto en una semana de Liga: el mismo grupo que puntúa (R21).

    El puesto se calcula aquí con la misma regla que `recompute_group` (empates comparten el
    mejor), así coincide con los puntos aunque una participación de una temporada congelada no
    tenga fila de puntos. Solo marcas validadas (`best_result`, R9).
    """
    rows = session.execute(
        _challenge_rows_query(week_start).where(Participation.challenge_id == challenge_id)
    ).all()
    return _rank_challenge_rows(rows)


def week_leaderboards(
    session: Session, week_start: date
) -> list[tuple[Challenge, list[ChallengeRankingRow]]]:
    """Clasificación de cada reto de Liga publicado en una semana (ADR 0011, «Líderes»).

    Una sola consulta para todas las marcas de la semana; los puestos, igual que
    `challenge_week_ranking`. Incluye los retos sin marcas (lista vacía), en el orden del
    catálogo, para invitar a ser el primero.
    """
    challenges = session.scalars(
        select(Challenge)
        .where(Challenge.status == "published", Challenge.league_eligible.is_(True))
        .order_by(Challenge.sort_order, Challenge.id)
    ).all()
    by_challenge: dict[uuid.UUID, list[Any]] = {}
    for row in session.execute(_challenge_rows_query(week_start)).all():
        by_challenge.setdefault(row.challenge_id, []).append(row)
    return [(c, _rank_challenge_rows(by_challenge.get(c.id, []))) for c in challenges]


def _challenge_rows_query(
    week_start: date,
) -> Select[uuid.UUID, uuid.UUID, int | None, str, str, str, str | None, int]:
    return (
        select(
            Participation.challenge_id,
            Participation.user_id,
            Participation.best_result,
            Participation.better,
            Profile.username,
            Profile.display_name,
            Profile.avatar_url,
            ParticipationScore.points,
        )
        .join(Profile, Profile.id == Participation.user_id)
        .outerjoin(ParticipationScore, ParticipationScore.participation_id == Participation.id)
        .where(
            Participation.mode == "league",
            Participation.league_week_start == week_start,
            Participation.best_result.is_not(None),
        )
    )


def _rank_challenge_rows(rows: Sequence[Any]) -> list[ChallengeRankingRow]:
    if not rows:
        return []
    higher = rows[0].better == "higher"
    ordered = sorted(
        rows,
        key=lambda r: ((-(r.best_result or 0)) if higher else (r.best_result or 0), r.username),
    )
    ranks = competition_ranks([r.best_result or 0 for r in ordered], higher_is_better=higher)
    return [
        ChallengeRankingRow(
            user_id=r.user_id,
            username=r.username,
            display_name=r.display_name,
            avatar_url=r.avatar_url,
            rank=rank,
            best_result=int(r.best_result or 0),
            points=r.points,
        )
        for r, rank in zip(ordered, ranks, strict=True)
    ]


def row_ahead(rows: Iterable[RankingRow], mine: RankingRow) -> RankingRow | None:
    """El jugador justo por delante (ADR 0011, «Tu temporada»): el último con mejor puesto.

    `rows` va en orden de clasificación. Con empate por delante, el primero de los empatados
    por usuario. Nulo si vas primero (o empatado en cabeza).
    """
    ahead: RankingRow | None = None
    for row in rows:
        if row.rank >= mine.rank:
            break
        if ahead is None or row.rank != ahead.rank:
            ahead = row
    return ahead


def season_breakdown(session: Session, user_id: uuid.UUID, season_id: str) -> list[ScoreItem]:
    """De dónde salen los puntos de un jugador en una temporada (ADR 0011).

    Una fila por participación de Liga puntuada; la suma de `points` es exactamente su total en
    el ranking vivo de la temporada (R18). Las más recientes primero.
    """
    rows = session.execute(
        select(ParticipationScore, Participation.best_result, Challenge)
        .join(Participation, Participation.id == ParticipationScore.participation_id)
        .join(Challenge, Challenge.id == ParticipationScore.challenge_id)
        .where(ParticipationScore.user_id == user_id, ParticipationScore.season_id == season_id)
        .order_by(
            ParticipationScore.league_week_start.desc(),
            ParticipationScore.points.desc(),
            Challenge.title,
        )
    ).all()
    return [
        ScoreItem(
            challenge=challenge_ref(challenge),
            league_week_start=score.league_week_start,
            best_result=int(best or 0),
            rank=score.rank,
            field_size=score.field_size,
            points=score.points,
        )
        for score, best, challenge in rows
    ]


SEASON_HISTORY_LIMIT = 12


def season_history(
    session: Session, user_id: uuid.UUID, *, limit: int = SEASON_HISTORY_LIMIT
) -> list[SeasonHistoryItem]:
    """Temporadas cerradas en las que puntuó, de la más reciente a la más antigua.

    Sale de `season_standings` (la clasificación congelada al cerrar): no cambia nunca. Una sola
    consulta con el total de clasificados por temporada.
    """
    totals = (
        select(SeasonStanding.season_id, func.count().label("total"))
        .group_by(SeasonStanding.season_id)
        .subquery()
    )
    rows = session.execute(
        select(
            SeasonStanding.season_id,
            SeasonStanding.rank,
            SeasonStanding.points,
            SeasonStanding.participations,
            totals.c.total,
        )
        .join(totals, totals.c.season_id == SeasonStanding.season_id)
        .where(SeasonStanding.user_id == user_id)
        .order_by(SeasonStanding.season_id.desc())
        .limit(limit)
    )
    return [
        SeasonHistoryItem(
            season_id=season_id,
            rank=rank,
            points=points,
            participations=participations,
            total_players=int(total),
        )
        for season_id, rank, points, participations, total in rows
    ]


def season_position(session: Session, user_id: uuid.UUID, season_id: str) -> int | None:
    """Puesto del jugador en el ranking de la temporada; nulo si aún no puntúa.

    Cerrada: el puesto congelado. Viva: 1 + jugadores con más puntos (ranking de competición),
    sin calcular la clasificación entera.
    """
    season = session.get(Season, season_id)
    if season is not None and season.closed_at is not None:
        return session.scalar(
            select(SeasonStanding.rank).where(
                SeasonStanding.season_id == season_id, SeasonStanding.user_id == user_id
            )
        )
    totals = (
        select(ParticipationScore.user_id, func.sum(ParticipationScore.points).label("points"))
        .where(ParticipationScore.season_id == season_id)
        .group_by(ParticipationScore.user_id)
        .subquery()
    )
    mine = session.scalar(select(totals.c.points).where(totals.c.user_id == user_id))
    if mine is None:
        return None
    ahead = session.scalar(select(func.count()).select_from(totals).where(totals.c.points > mine))
    return int(ahead or 0) + 1


def _live_rows(session: Session, season_id: str | None) -> list[RankingRow]:
    """Suma la proyección por jugador (de una temporada o de todas) con ranking de competición."""
    totals_query = select(
        ParticipationScore.user_id,
        func.sum(ParticipationScore.points).label("points"),
        func.count().label("participations"),
    ).group_by(ParticipationScore.user_id)
    if season_id is not None:
        totals_query = totals_query.where(ParticipationScore.season_id == season_id)
    totals = totals_query.subquery()
    query = (
        select(
            totals.c.user_id,
            Profile.username,
            Profile.display_name,
            Profile.avatar_url,
            func.rank().over(order_by=totals.c.points.desc()).label("rank"),
            totals.c.points,
            totals.c.participations,
        )
        .join(Profile, Profile.id == totals.c.user_id)
        .order_by(totals.c.points.desc(), Profile.username)
    )
    return [
        RankingRow(
            user_id=r.user_id,
            username=r.username,
            display_name=r.display_name,
            avatar_url=r.avatar_url,
            rank=int(r.rank),
            points=int(r.points),
            participations=int(r.participations),
        )
        for r in session.execute(query)
    ]


def _ensure_season(session: Session, window: SeasonWindow) -> None:
    session.execute(
        insert(Season)
        .values(
            id=window.id,
            starts_at=window.starts_at,
            ends_at=window.ends_at,
            freezes_at=window.freezes_at,
        )
        .on_conflict_do_nothing(index_elements=[Season.id])
    )


def _apply_score(
    session: Session,
    participation: Participation,
    current: ParticipationScore | None,
    window: SeasonWindow,
    *,
    rank: int,
    field_size: int,
    now: datetime,
) -> None:
    points = score_for(rank, field_size)
    previous = current.points if current is not None else 0
    if current is None:
        session.add(
            ParticipationScore(
                participation_id=participation.id,
                user_id=participation.user_id,
                season_id=window.id,
                challenge_id=participation.challenge_id,
                league_week_start=participation.league_week_start,
                points=points,
                rank=rank,
                field_size=field_size,
                table_version=CURRENT_TABLE.version,
                updated_at=now,
            )
        )
    elif (current.points, current.rank, current.field_size) != (points, rank, field_size):
        current.points = points
        current.rank = rank
        current.field_size = field_size
        current.table_version = CURRENT_TABLE.version
        current.updated_at = now
    if points == previous:
        return
    sequence = (
        session.scalar(
            select(func.count())
            .select_from(LedgerEntry)
            .where(LedgerEntry.participation_id == participation.id)
        )
        or 0
    ) + 1
    session.add(
        LedgerEntry(
            user_id=participation.user_id,
            asset="ranking_points",
            delta=points - previous,
            season_id=window.id,
            reason=LEDGER_REASON_LEAGUE_SCORE,
            participation_id=participation.id,
            idempotency_key=f"{LEDGER_REASON_LEAGUE_SCORE}:{participation.id}:{sequence}",
        )
    )
    session.flush()
