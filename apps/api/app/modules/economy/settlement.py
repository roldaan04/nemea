"""Cierre de la semana de Liga (economy-v2, ADR 0009): reparto de diamantes y XP de puesto.

Los diamantes se podrán canjear y no se pueden recuperar una vez gastados, así que no se dan con
cada validación (el grupo aún puede cambiar) sino al cerrar la semana, el lunes + 24 h, con:

- Liga: los puntos, el puesto y el tamaño del grupo de la proyección de puntos (R15, R21, R22).
- Libre: el puesto entre todos los resultados validados del reto, con tope semanal (R15, R16).

Después del cierre, una validación tardía cobra a su dueño lo que le toque y **solo sube**: nadie
pierde lo que ya cobró. El cierre es idempotente (`week_settlements` + claves del libro) y se lanza
con `app.scripts.settle_weeks` (cron del despliegue, Fase 9).
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.economy import achievements
from app.modules.economy.ledger import Ledger, PendingEntry, next_sequence
from app.modules.economy.models import ParticipationReward, WeekSettlement
from app.modules.economy.policy import CURRENT_ECONOMY, league_position_xp, performance_diamonds
from app.modules.participations.models import Participation
from app.modules.participations.week import league_week
from app.modules.ranking.models import ParticipationScore
from app.modules.ranking.scoring import CURRENT_TABLE, score_for

WEEK = timedelta(days=7)
_WEEK_LOCK_NAMESPACE = 1005


class WeekNotSettleableError(Exception):
    """Una semana no se cierra antes del lunes siguiente + el margen de validación."""


def settles_at(week_start: date, business_timezone: ZoneInfo) -> datetime:
    """Instante en que cierra la semana de Liga `week_start` para repartir (lunes + margen)."""
    next_monday = datetime.combine(week_start + WEEK, time(0), tzinfo=business_timezone)
    return next_monday.astimezone(UTC) + CURRENT_ECONOMY.settlement_delay


def is_settled(session: Session, week_start: date) -> bool:
    return session.get(WeekSettlement, week_start) is not None


def settle_league(
    session: Session,
    ledger: Ledger,
    participation: Participation,
    *,
    points: int,
    rank: int,
    field_size: int,
    now: datetime,
) -> None:
    """Sube diamantes (R15) y XP de puesto (R22) de una participación de Liga a lo que le toca."""
    challenge = session.get(Challenge, participation.challenge_id)
    if challenge is None:  # pragma: no cover - FK RESTRICT
        return
    reward = reward_row(session, participation, now)
    diamonds = performance_diamonds(
        points, challenge.diamonds_min or 0, challenge.diamonds_max or 0, CURRENT_TABLE.podium[0]
    )
    xp_position = league_position_xp(rank, field_size)
    if diamonds > reward.diamonds:
        adjust(
            session,
            ledger,
            participation,
            "league_diamonds",
            asset="diamonds",
            delta=diamonds - reward.diamonds,
        )
        reward.diamonds = diamonds
    if xp_position > reward.xp_position:
        adjust(
            session,
            ledger,
            participation,
            "league_position_xp",
            asset="xp",
            delta=xp_position - reward.xp_position,
        )
        reward.xp_position = xp_position
    reward.settled_at = reward.settled_at or now
    reward.updated_at = now


def settle_free(
    session: Session, ledger: Ledger, participation: Participation, *, now: datetime
) -> None:
    """Sube los diamantes de un Libre (R15) según su puesto entre todos los resultados validados
    del reto, sin pasar del tope semanal de diamantes de Libres de la persona (R16)."""
    challenge = session.get(Challenge, participation.challenge_id)
    if challenge is None:  # pragma: no cover - FK RESTRICT
        return
    reward = reward_row(session, participation, now)
    computed = free_diamonds(session, participation, challenge)
    used_elsewhere = sum(
        session.scalars(
            select(ParticipationReward.diamonds)
            .join(Participation, Participation.id == ParticipationReward.participation_id)
            .where(
                ParticipationReward.user_id == participation.user_id,
                ParticipationReward.settles_at == reward.settles_at,
                ParticipationReward.participation_id != participation.id,
                Participation.mode == "free",
            )
        )
    )
    target = min(computed, max(CURRENT_ECONOMY.free_weekly_diamond_cap - used_elsewhere, 0))
    if target > reward.diamonds:
        adjust(
            session,
            ledger,
            participation,
            "free_diamonds",
            asset="diamonds",
            delta=target - reward.diamonds,
        )
        reward.diamonds = target
    reward.settled_at = reward.settled_at or now
    reward.updated_at = now


def reward_row(
    session: Session, participation: Participation, now: datetime
) -> ParticipationReward:
    reward = session.get(ParticipationReward, participation.id, populate_existing=True)
    if reward is None:
        reward = ParticipationReward(
            participation_id=participation.id,
            user_id=participation.user_id,
            xp_base=0,
            xp_position=0,
            diamonds=0,
            updated_at=now,
        )
        session.add(reward)
    return reward


def adjust(
    session: Session,
    ledger: Ledger,
    participation: Participation,
    reason: str,
    *,
    asset: str,
    delta: int,
) -> None:
    if delta == 0:
        return
    sequence = next_sequence(session, participation.id, reason)
    ledger.add(
        PendingEntry(
            participation.user_id,
            asset,
            delta,
            reason,
            f"{reason}:{participation.id}:{sequence}",
            participation_id=participation.id,
        )
    )


def free_diamonds(session: Session, participation: Participation, challenge: Challenge) -> int:
    results = [
        int(value)
        for value in session.scalars(
            select(Participation.best_result).where(
                Participation.challenge_id == participation.challenge_id,
                Participation.best_result.is_not(None),
            )
        )
        if value is not None
    ]
    # `results` ya incluye esta participación (su `best_result` está guardado).
    best = int(participation.best_result or 0)
    higher = participation.better == "higher"
    rank = 1 + sum(1 for other in results if (other > best if higher else other < best))
    points = score_for(rank, len(results))
    return performance_diamonds(
        points, challenge.diamonds_min or 0, challenge.diamonds_max or 0, CURRENT_TABLE.podium[0]
    )


def settle_week(
    session: Session, week_start: date, *, now: datetime, business_timezone: ZoneInfo
) -> int:
    """Reparte los diamantes y la XP de puesto de la semana `week_start`. Hace commit.

    Idempotente: una semana ya cerrada devuelve 0. Devuelve las participaciones repartidas.

    Raises:
        WeekNotSettleableError: aún no ha pasado el lunes siguiente + el margen.
    """
    session.execute(
        text("SELECT pg_advisory_xact_lock(:ns, hashtext(:key))"),
        {"ns": _WEEK_LOCK_NAMESPACE, "key": str(week_start)},
    )
    if is_settled(session, week_start):
        session.rollback()
        return 0
    deadline = settles_at(week_start, business_timezone)
    if now < deadline:
        raise WeekNotSettleableError(str(week_start))
    ledger = Ledger()
    rows = session.execute(
        select(Participation, ParticipationReward)
        .join(ParticipationReward, ParticipationReward.participation_id == Participation.id)
        .where(ParticipationReward.settles_at == deadline, ParticipationReward.settled_at.is_(None))
        .order_by(Participation.created_at, Participation.id)
        .execution_options(populate_existing=True)
    ).all()
    for participation, _ in rows:
        if participation.mode == "league":
            score = session.get(ParticipationScore, participation.id)
            if score is None:  # validada con la temporada ya congelada: sin puntos (R20)
                reward_row(session, participation, now).settled_at = now
                continue
            settle_league(
                session,
                ledger,
                participation,
                points=score.points,
                rank=score.rank,
                field_size=score.field_size,
                now=now,
            )
        else:
            settle_free(session, ledger, participation, now=now)
    session.add(WeekSettlement(week_start=week_start, settled_at=now, participations=len(rows)))
    session.flush()
    ledger.flush(session, now=now)
    achievements.evaluate(session, ledger, {p.user_id for p, _ in rows}, now=now)
    session.commit()
    return len(rows)


def due_weeks(session: Session, *, now: datetime, business_timezone: ZoneInfo) -> list[date]:
    """Semanas ya cerrables y sin cerrar, en orden: desde la siguiente a la última cerrada (o la
    de la primera participación) hasta la última cuyo plazo ya pasó."""
    last = session.scalar(select(func.max(WeekSettlement.week_start)))
    if last is None:
        first = session.scalar(select(func.min(Participation.created_at)))
        if first is None:
            return []
        week = league_week(first, business_timezone).start
    else:
        week = last + WEEK
    weeks: list[date] = []
    while settles_at(week, business_timezone) <= now:
        weeks.append(week)
        week += WEEK
    return weeks


def settle_due_weeks(session: Session, *, now: datetime, business_timezone: ZoneInfo) -> list[date]:
    """Cierra todas las semanas pendientes (idempotente). Devuelve las cerradas en esta llamada."""
    settled = []
    for week in due_weeks(session, now=now, business_timezone=business_timezone):
        settle_week(session, week, now=now, business_timezone=business_timezone)
        settled.append(week)
    return settled
