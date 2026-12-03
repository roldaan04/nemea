"""Cobros y recompensas de la economía (Fase 6, ADR 0007; economy-v2, ADR 0009). No hace commit.

Lo usan otros módulos dentro de sus transacciones (con el cerrojo de usuario ya tomado):
- `open_wallet`: al crear el perfil (monedas de bienvenida).
- `sync_weekly_coins`: abona las monedas semanales pendientes (R11 v2).
- `charge_entry`: al crear una participación (Liga y Libre, de las monedas; R11, R13).
- `reward_validation`: al validar un intento (XP base, monedas de actividad, récord).
- `apply_league_rewards`: en el recálculo de un grupo de Liga; solo actúa si la semana ya cerró.
- `reward_season_end`: al cerrar una temporada (XP final y «Ganador de temporada»).

Los diamantes y la XP de puesto se reparten al cerrar la semana (`settlement.settle_week`): así
nadie gasta lo que luego habría que quitarle. Las recompensas solo nacen de una validación, de un
cierre de semana o de un cierre de temporada: no hay endpoint que conceda diamantes, XP ni monedas.
"""

import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.economy.achievements import ACHIEVEMENTS_BY_KEY, unlock
from app.modules.economy.errors import InsufficientCoinsError
from app.modules.economy.ledger import Ledger, PendingEntry
from app.modules.economy.models import (
    Celebration,
    PersonalRecord,
    Wallet,
)
from app.modules.economy.policy import (
    CURRENT_ECONOMY,
    season_end_xp,
)
from app.modules.economy.settlement import (
    is_settled,
    reward_row,
    settle_free,
    settle_league,
    settles_at,
)
from app.modules.participations.models import Participation
from app.modules.participations.week import league_week
from app.modules.profiles.models import Profile

WEEK = timedelta(days=7)


def open_wallet(session: Session, ledger: Ledger, user_id: uuid.UUID) -> None:
    """Crea el monedero (vacío) y añade las monedas de bienvenida (R10). Idempotente."""
    session.execute(insert(Wallet).values(user_id=user_id).on_conflict_do_nothing())
    ledger.add(
        PendingEntry(
            user_id, "coins", CURRENT_ECONOMY.welcome_coins, "welcome", f"welcome:{user_id}"
        )
    )


def sync_weekly_coins(
    session: Session, user_id: uuid.UUID, *, now: datetime, business_timezone: ZoneInfo
) -> int:
    """Abona las monedas semanales de cada semana de Liga aún sin abonar, hasta la actual (R11 v2).

    Siempre se dan (también las semanas sin entrar), desde la semana en que se creó el perfil.
    Toma el monedero con `FOR UPDATE` y escribe en el libro con clave por semana: dos peticiones
    a la vez no abonan dos veces. Hace `flush` del libro, no commit. Devuelve lo abonado.
    """
    wallet = session.get(Wallet, user_id, with_for_update=True, populate_existing=True)
    if wallet is None:
        return 0
    current = league_week(now, business_timezone).start
    if wallet.weekly_coins_through is not None and wallet.weekly_coins_through >= current:
        return 0
    if wallet.weekly_coins_through is None:
        created_at = session.scalar(select(Profile.created_at).where(Profile.id == user_id))
        week = league_week(created_at or now, business_timezone).start
    else:
        week = wallet.weekly_coins_through + WEEK
    ledger = Ledger()
    while week <= current:
        ledger.add(
            PendingEntry(
                user_id,
                "coins",
                CURRENT_ECONOMY.weekly_coins,
                "weekly_coins",
                f"weekly_coins:{user_id}:{week}",
                week_start=week,
            )
        )
        week += WEEK
    wallet.weekly_coins_through = current
    applied = ledger.flush(session, now=now)
    return sum(entry.delta for entry in applied)


def charge_entry(
    session: Session, ledger: Ledger, participation: Participation, challenge: Challenge
) -> None:
    """Cobra la entrada de una participación recién creada de las monedas (R11 v2, R13).

    Liga y Libre pagan igual; las monedas semanales cubren los 3 retos de Liga. Quien llama debe
    haber abonado antes las monedas semanales (`sync_weekly_coins`).

    Raises:
        InsufficientCoinsError: sin monedas suficientes.
    """
    cost = challenge.entry_cost_coins or 0
    user_id = participation.user_id
    wallet = session.get(Wallet, user_id, with_for_update=True, populate_existing=True)
    balance = wallet.coins if wallet is not None else 0
    if balance < cost:
        raise InsufficientCoinsError(cost=cost, balance=balance)
    reason = "league_entry" if participation.mode == "league" else "free_entry"
    ledger.add(
        PendingEntry(
            user_id,
            "coins",
            -cost,
            reason,
            f"entry:{participation.id}",
            participation_id=participation.id,
        )
    )


def reward_validation(
    session: Session,
    ledger: Ledger,
    participation: Participation,
    *,
    now: datetime,
    business_timezone: ZoneInfo,
) -> None:
    """Recompensas propias de una participación al validarse un intento (no las de grupo).

    - XP base, una vez por participación (R22).
    - 50 monedas, una vez por semana de Liga con alguna validación (R10).
    - Récord personal (R24).
    - Marca el cierre de su semana (`settles_at`). Si la semana ya cerró, un Libre cobra ya sus
      diamantes (R15, R16); los de Liga los ajusta `apply_league_rewards` tras el recálculo.
    """
    if participation.best_result is None:
        return
    reward = reward_row(session, participation, now)
    user_id = participation.user_id
    week_start = (
        participation.league_week_start
        or league_week(participation.created_at, business_timezone).start
    )
    reward.settles_at = settles_at(week_start, business_timezone)
    ledger.add(
        PendingEntry(
            user_id,
            "xp",
            CURRENT_ECONOMY.xp_base,
            "participation_xp",
            f"participation_xp:{participation.id}",
            participation_id=participation.id,
        )
    )
    reward.xp_base = CURRENT_ECONOMY.xp_base
    ledger.add(
        PendingEntry(
            user_id,
            "coins",
            CURRENT_ECONOMY.weekly_activity_coins,
            "weekly_activity",
            f"weekly_activity:{user_id}:{league_week(now, business_timezone).start}",
        )
    )
    if participation.mode == "free" and is_settled(session, week_start):
        settle_free(session, ledger, participation, now=now)
    _update_record(session, participation, now)


def apply_league_rewards(
    session: Session,
    ledger: Ledger,
    participation: Participation,
    *,
    points: int,
    rank: int,
    field_size: int,
    now: datetime,
) -> None:
    """Diamantes y XP por puesto en Liga de una participación de una semana YA cerrada.

    Antes del cierre no hace nada: se reparten en `settlement.settle_week` con el grupo final.
    Tras el cierre (validaciones tardías) solo suben: nadie pierde lo que ya cobró.
    """
    week_start = participation.league_week_start
    if week_start is None or not is_settled(session, week_start):
        return
    settle_league(
        session, ledger, participation, points=points, rank=rank, field_size=field_size, now=now
    )


def reward_season_end(
    session: Session,
    ledger: Ledger,
    season_id: str,
    standings: list[tuple[uuid.UUID, int]],
    *,
    now: datetime,
) -> None:
    """XP de fin de temporada por puesto final y logro «Ganador de temporada» (R20, R22, R25)."""
    total = len(standings)
    winner = ACHIEVEMENTS_BY_KEY["season_winner"]
    for user_id, rank in standings:
        xp = season_end_xp(rank, total)
        ledger.add(
            PendingEntry(
                user_id,
                "xp",
                xp,
                "season_end_xp",
                f"season_xp:{season_id}:{user_id}",
                season_id=season_id,
            )
        )
        session.add(
            Celebration(
                user_id=user_id,
                kind="season_end",
                payload={"season_id": season_id, "rank": rank, "players": total, "xp": xp},
                created_at=now,
            )
        )
        if rank == 1:
            unlock(session, ledger, user_id, winner, now=now)


def _update_record(session: Session, participation: Participation, now: datetime) -> None:
    value = int(participation.best_result or 0)
    record = session.get(
        PersonalRecord, (participation.user_id, participation.challenge_id), populate_existing=True
    )
    if record is None:
        session.add(
            PersonalRecord(
                user_id=participation.user_id,
                challenge_id=participation.challenge_id,
                best_value=value,
                participation_id=participation.id,
                achieved_at=now,
            )
        )
        return
    improves = (
        value > record.best_value if participation.better == "higher" else value < record.best_value
    )
    if not improves:
        return
    previous = record.best_value
    record.best_value = value
    record.participation_id = participation.id
    record.achieved_at = now
    title = session.scalar(
        select(Challenge.title).where(Challenge.id == participation.challenge_id)
    )
    session.add(
        Celebration(
            user_id=participation.user_id,
            kind="record",
            payload={
                "challenge_id": str(participation.challenge_id),
                "challenge_title": title,
                "metric_kind": participation.metric_kind,
                "previous": previous,
                "value": value,
            },
            created_at=now,
        )
    )
