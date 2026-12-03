"""Cobros y recompensas de la economía (Fase 6, ADR 0007). No hace commit.

Lo usan otros módulos dentro de sus transacciones (con el cerrojo de usuario ya tomado):
- `open_wallet`: al crear el perfil (monedas de bienvenida).
- `charge_entry`: al crear una participación (R11, R13).
- `reward_validation`: al validar un intento (R15, R22, R24, monedas semanales).
- `apply_league_rewards`: en el recálculo de un grupo de Liga (diamantes y XP por puesto).
- `reward_season_end`: al cerrar una temporada (XP final y «Ganador de temporada»).

Las recompensas solo nacen de una validación o de un cierre: no hay endpoint que conceda
diamantes, XP ni monedas (R12, R14).
"""

import uuid
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.economy.achievements import ACHIEVEMENTS_BY_KEY, unlock
from app.modules.economy.errors import InsufficientCoinsError
from app.modules.economy.ledger import Ledger, PendingEntry, next_sequence
from app.modules.economy.models import Celebration, ParticipationReward, PersonalRecord, Wallet
from app.modules.economy.policy import (
    CURRENT_ECONOMY,
    league_position_xp,
    performance_diamonds,
    season_end_xp,
)
from app.modules.participations.models import Participation
from app.modules.ranking.scoring import CURRENT_TABLE, score_for


def open_wallet(session: Session, ledger: Ledger, user_id: uuid.UUID) -> None:
    """Crea el monedero (vacío) y añade las monedas de bienvenida (R10). Idempotente."""
    session.execute(insert(Wallet).values(user_id=user_id).on_conflict_do_nothing())
    ledger.add(
        PendingEntry(
            user_id, "coins", CURRENT_ECONOMY.welcome_coins, "welcome", f"welcome:{user_id}"
        )
    )


def league_bonus_remaining(wallet: Wallet | None, week_start: date) -> int:
    """Bonus de Liga que queda esta semana. Sin asiento de esta semana, el bonus entero (R11)."""
    if wallet is None or wallet.league_bonus_week != week_start:
        return CURRENT_ECONOMY.league_weekly_bonus
    return wallet.league_bonus_coins


def charge_entry(
    session: Session,
    ledger: Ledger,
    participation: Participation,
    challenge: Challenge,
    week_start: date,
) -> None:
    """Cobra la entrada de una participación recién creada.

    - Liga (R11, decisión #7): del bonus semanal reservado; nunca de las monedas generales. Si el
      coste superara lo que queda (catálogo futuro más caro), solo se cobra lo que queda.
    - Libre (R13): de las monedas generales.

    Raises:
        InsufficientCoinsError: Libre sin monedas suficientes.
    """
    cost = challenge.entry_cost_coins or 0
    user_id = participation.user_id
    wallet = session.get(Wallet, user_id, with_for_update=True, populate_existing=True)
    key = f"entry:{participation.id}"
    if participation.mode == "league":
        if wallet is None or wallet.league_bonus_week != week_start:
            ledger.add(
                PendingEntry(
                    user_id,
                    "coins_league_bonus",
                    CURRENT_ECONOMY.league_weekly_bonus,
                    "league_weekly_bonus",
                    f"league_bonus:{user_id}:{week_start}",
                    week_start=week_start,
                )
            )
        charged = min(cost, league_bonus_remaining(wallet, week_start))
        ledger.add(
            PendingEntry(
                user_id,
                "coins_league_bonus",
                -charged,
                "league_entry",
                key,
                participation_id=participation.id,
                week_start=week_start,
            )
        )
        return
    balance = wallet.coins if wallet is not None else 0
    if balance < cost:
        raise InsufficientCoinsError(cost=cost, balance=balance)
    ledger.add(
        PendingEntry(user_id, "coins", -cost, "free_entry", key, participation_id=participation.id)
    )


def reward_validation(
    session: Session,
    ledger: Ledger,
    participation: Participation,
    *,
    week_start: date,
    now: datetime,
) -> None:
    """Recompensas propias de una participación al validarse un intento (no las de grupo).

    - XP base, una vez por participación (R22).
    - 50 monedas, una vez por semana de Liga con alguna validación (decisión 2026-12-03).
    - Libre: diamantes por percentil frente a todos los resultados validados del reto (R15,
      decisión #8, sin tope). Solo suben: una validación peor no quita lo ganado.
    - Récord personal (R24).
    """
    if participation.best_result is None:
        return
    reward = _reward_row(session, participation, now)
    user_id = participation.user_id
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
            f"weekly_activity:{user_id}:{week_start}",
        )
    )
    if participation.mode == "free":
        _reward_free_diamonds(session, ledger, participation, reward)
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
    """Diamantes y XP por puesto en Liga; se ajustan con el grupo hasta congelar (decisión
    2026-12-03), con asientos +/− como los puntos. Quien llama ya comprobó la congelación."""
    challenge = session.get(Challenge, participation.challenge_id)
    if challenge is None:  # pragma: no cover - FK RESTRICT
        return
    reward = _reward_row(session, participation, now)
    diamonds = performance_diamonds(
        points, challenge.diamonds_min or 0, challenge.diamonds_max or 0, CURRENT_TABLE.podium[0]
    )
    xp_position = league_position_xp(rank, field_size)
    _adjust(
        session,
        ledger,
        participation,
        "league_diamonds",
        asset="diamonds",
        delta=diamonds - reward.diamonds,
    )
    _adjust(
        session,
        ledger,
        participation,
        "league_position_xp",
        asset="xp",
        delta=xp_position - reward.xp_position,
    )
    reward.diamonds = diamonds
    reward.xp_position = xp_position
    reward.updated_at = now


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


def _reward_row(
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


def _adjust(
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


def _reward_free_diamonds(
    session: Session, ledger: Ledger, participation: Participation, reward: ParticipationReward
) -> None:
    challenge = session.get(Challenge, participation.challenge_id)
    if challenge is None:  # pragma: no cover - FK RESTRICT
        return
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
    diamonds = performance_diamonds(
        points, challenge.diamonds_min or 0, challenge.diamonds_max or 0, CURRENT_TABLE.podium[0]
    )
    if diamonds > reward.diamonds:
        _adjust(
            session,
            ledger,
            participation,
            "free_diamonds",
            asset="diamonds",
            delta=diamonds - reward.diamonds,
        )
        reward.diamonds = diamonds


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
