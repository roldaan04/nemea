"""Logros (R25) como datos: condición + recompensa, sin `if` dispersos por el código.

Un logro se gana una vez y no se pierde, aunque después cambie lo que lo provocó (p. ej. bajar
del podio). Cada desbloqueo da su recompensa por el libro (clave idempotente) y deja una
celebración. Recompensas aceptadas el 2026-12-03 (provisionales).
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final, Literal

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.economy.ledger import Ledger, PendingEntry
from app.modules.economy.models import Celebration, UserAchievement, Wallet
from app.modules.participations.models import Participation
from app.modules.ranking.models import ParticipationScore

ConditionKind = Literal[
    "validated_participations",
    "league_week_streak",
    "league_podium",
    "best_result",
    "diamonds_balance",
    "season_winner",
]
PODIUM_RANK = 3


@dataclass(frozen=True, slots=True)
class Achievement:
    key: str
    title: str
    description: str
    condition: ConditionKind
    threshold: int = 1
    challenge_slug: str | None = None
    reward_xp: int = 0
    reward_diamonds: int = 0


ACHIEVEMENTS: Final[tuple[Achievement, ...]] = (
    Achievement(
        key="first_challenge",
        title="Primer reto",
        description="Te validan tu primer reto.",
        condition="validated_participations",
        reward_xp=50,
    ),
    Achievement(
        key="four_week_streak",
        title="4 semanas seguidas",
        description="Te validan un reto de Liga 4 semanas seguidas.",
        condition="league_week_streak",
        threshold=4,
        reward_xp=200,
    ),
    Achievement(
        key="first_podium",
        title="Primer podio",
        description="Quedas entre los 3 primeros de tu grupo en un reto de Liga.",
        condition="league_podium",
        reward_xp=100,
        reward_diamonds=25,
    ),
    Achievement(
        key="ball_500",
        title="500 toques",
        description="Llegas a 500 toques en Dominio de balón.",
        condition="best_result",
        threshold=500,
        challenge_slug="dominio-de-balon",
        reward_xp=150,
    ),
    Achievement(
        key="triples_10",
        title="10 triples",
        description="Encadenas 10 triples en Triples seguidos.",
        condition="best_result",
        threshold=10,
        challenge_slug="triples-seguidos",
        reward_xp=150,
    ),
    Achievement(
        key="diamonds_100",
        title="Primeros 100 diamantes",
        description="Reúnes 100 diamantes.",
        condition="diamonds_balance",
        threshold=100,
        reward_xp=50,
    ),
    Achievement(
        key="season_winner",
        title="Ganador de temporada",
        description="Terminas una temporada en el 1.er puesto.",
        condition="season_winner",
        reward_xp=500,
        reward_diamonds=100,
    ),
)
ACHIEVEMENTS_BY_KEY: Final = {achievement.key: achievement for achievement in ACHIEVEMENTS}
_MAX_ROUNDS = 3  # una recompensa puede desbloquear otro logro (p. ej. diamantes → «100 diamantes»)


def evaluate(
    session: Session, ledger: Ledger, user_ids: Iterable[uuid.UUID], *, now: datetime
) -> None:
    """Desbloquea los logros que ya se cumplen y escribe sus recompensas (incluye `flush`).

    `season_winner` no se evalúa aquí: lo concede el cierre de temporada (`unlock`).
    """
    users = sorted(set(user_ids), key=str)
    for _ in range(_MAX_ROUNDS):
        unlocked_any = False
        for user_id in users:
            owned = _owned_keys(session, user_id)
            for achievement in ACHIEVEMENTS:
                if achievement.key in owned or achievement.condition == "season_winner":
                    continue
                if _is_met(session, user_id, achievement):
                    unlocked_any |= unlock(session, ledger, user_id, achievement, now=now)
        ledger.flush(session, now=now)
        if not unlocked_any:
            return


def unlock(
    session: Session, ledger: Ledger, user_id: uuid.UUID, achievement: Achievement, *, now: datetime
) -> bool:
    """Registra el logro (idempotente) y añade su recompensa al libro. No hace `flush`."""
    inserted = session.scalar(
        insert(UserAchievement)
        .values(user_id=user_id, achievement_key=achievement.key, unlocked_at=now)
        .on_conflict_do_nothing()
        .returning(UserAchievement.achievement_key)
    )
    if inserted is None:
        return False
    key = f"achievement:{achievement.key}:{user_id}"
    for asset, amount in (("xp", achievement.reward_xp), ("diamonds", achievement.reward_diamonds)):
        ledger.add(PendingEntry(user_id, asset, amount, "achievement", f"{key}:{asset}"))
    session.add(
        Celebration(
            user_id=user_id,
            kind="achievement",
            payload={
                "key": achievement.key,
                "title": achievement.title,
                "reward_xp": achievement.reward_xp,
                "reward_diamonds": achievement.reward_diamonds,
            },
            created_at=now,
        )
    )
    return True


def _owned_keys(session: Session, user_id: uuid.UUID) -> set[str]:
    return set(
        session.scalars(
            select(UserAchievement.achievement_key).where(UserAchievement.user_id == user_id)
        )
    )


def _is_met(session: Session, user_id: uuid.UUID, achievement: Achievement) -> bool:
    match achievement.condition:
        case "validated_participations":
            return _validated_count(session, user_id) >= achievement.threshold
        case "league_week_streak":
            return _longest_league_streak(session, user_id) >= achievement.threshold
        case "league_podium":
            return _has_podium(session, user_id)
        case "best_result":
            return _best_in_challenge(session, user_id, achievement) >= achievement.threshold
        case "diamonds_balance":
            wallet = session.get(Wallet, user_id, populate_existing=True)
            return wallet is not None and wallet.diamonds >= achievement.threshold
        case "season_winner":
            return False


def _validated(user_id: uuid.UUID) -> list[ColumnElement[bool]]:
    return [Participation.user_id == user_id, Participation.best_result.is_not(None)]


def _validated_count(session: Session, user_id: uuid.UUID) -> int:
    count = session.scalar(
        select(func.count()).select_from(Participation).where(*_validated(user_id))
    )
    return count or 0


def _longest_league_streak(session: Session, user_id: uuid.UUID) -> int:
    weeks = sorted(
        {
            week
            for week in session.scalars(
                select(Participation.league_week_start).where(
                    *_validated(user_id), Participation.mode == "league"
                )
            )
            if week is not None
        }
    )
    longest = current = 0
    previous: date | None = None
    for week in weeks:
        current = current + 1 if previous and week - previous == timedelta(days=7) else 1
        longest = max(longest, current)
        previous = week
    return longest


def _has_podium(session: Session, user_id: uuid.UUID) -> bool:
    return (
        session.scalar(
            select(ParticipationScore.participation_id)
            .where(ParticipationScore.user_id == user_id, ParticipationScore.rank <= PODIUM_RANK)
            .limit(1)
        )
        is not None
    )


def _best_in_challenge(session: Session, user_id: uuid.UUID, achievement: Achievement) -> int:
    best = session.scalar(
        select(func.max(Participation.best_result))
        .join(Challenge, Challenge.id == Participation.challenge_id)
        .where(*_validated(user_id), Challenge.slug == achievement.challenge_slug)
    )
    return int(best or 0)
