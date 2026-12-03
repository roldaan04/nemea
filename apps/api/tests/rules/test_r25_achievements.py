"""Regla R25: logros como datos. Se ganan una vez, no se pierden, y dan su XP por el libro.

Desde la economía v2 (ADR 0009) los logros dan SOLO XP: los diamantes nacen del rendimiento (R15).

Catálogo aceptado el 2026-12-03 (`app/modules/economy/achievements.py`). «Ganador de temporada»
se prueba en `tests/economy/test_season_end.py`.
"""

from collections.abc import Callable
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.economy.achievements import ACHIEVEMENTS
from app.modules.ranking.models import LedgerEntry
from tests.challenges.factories import add_challenge
from tests.economy.support import assert_wallet_matches_ledger, settle, validated_entry, wallet
from tests.participations.support import WEDNESDAY
from tests.ranking.support import participation
from tests.rules.conftest import Clock, Player


def _unlocked(client: TestClient, player: Player) -> set[str]:
    items = client.get("/me/achievements", headers=player.headers).json()["items"]
    return {i["key"] for i in items if i["unlocked_at"] is not None}


def test_catalogue_is_listed_with_locked_items(client: TestClient, newcomer: Player) -> None:
    items = client.get("/me/achievements", headers=newcomer.headers).json()["items"]

    assert [i["key"] for i in items] == [a.key for a in ACHIEVEMENTS]
    assert all(i["unlocked_at"] is None for i in items)


def test_first_challenge_and_first_podium_reward_once(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    no_diamonds = add_challenge(db_session, diamonds_min=0, diamonds_max=0)
    validated_entry(client, newcomer, reviewer, no_diamonds.id, 10)
    validated_entry(
        client, newcomer, reviewer, add_challenge(db_session, diamonds_min=0, diamonds_max=0).id, 10
    )

    assert _unlocked(client, newcomer) == {"first_challenge", "first_podium"}
    rewards = sorted(
        (asset, delta)
        for asset, delta in db_session.execute(
            select(LedgerEntry.asset, LedgerEntry.delta).where(
                LedgerEntry.user_id == newcomer.id, LedgerEntry.reason == "achievement"
            )
        )
    )
    assert rewards == [("xp", 50), ("xp", 100)]  # sin diamantes
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_an_achievement_is_never_lost(
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    podium = make_newcomer()
    entry = validated_entry(client, podium, reviewer, challenge.id, 1)
    for _ in range(3):  # tres jugadores mejores le sacan del podio
        validated_entry(client, make_newcomer(), reviewer, challenge.id, 50)

    assert participation(client, podium, entry["id"])["league_rank"] == 4
    assert "first_podium" in _unlocked(client, podium)


def test_best_result_achievements_need_their_challenge(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    ball = add_challenge(db_session, slug="dominio-de-balon")
    other = add_challenge(db_session)

    validated_entry(client, newcomer, reviewer, other.id, 900, mode="free")
    assert "ball_500" not in _unlocked(client, newcomer)

    validated_entry(client, newcomer, reviewer, ball.id, 500, mode="free")
    assert "ball_500" in _unlocked(client, newcomer)


def test_hundred_diamonds_unlocks_at_the_weekly_close(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)  # 50 💎
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)  # 50 💎
    assert "diamonds_100" not in _unlocked(client, newcomer)  # aún sin repartir

    settle(db_session)

    assert wallet(client, newcomer)["diamonds"] == 100
    assert "diamonds_100" in _unlocked(client, newcomer)


def test_achievements_only_give_xp() -> None:
    assert all(not hasattr(a, "reward_diamonds") for a in ACHIEVEMENTS)


def test_four_consecutive_league_weeks(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player, clock: Clock
) -> None:
    for week in range(4):
        clock.now = WEDNESDAY + timedelta(weeks=week)
        assert "four_week_streak" not in _unlocked(client, newcomer)
        validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)

    assert "four_week_streak" in _unlocked(client, newcomer)


def test_a_gap_breaks_the_streak(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player, clock: Clock
) -> None:
    for week in (0, 1, 2, 4):
        clock.now = WEDNESDAY + timedelta(weeks=week)
        validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)

    assert "four_week_streak" not in _unlocked(client, newcomer)


def test_unlocking_leaves_a_celebration(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10, mode="free")

    items = client.get("/me/celebrations", headers=newcomer.headers).json()["items"]
    titles = {c["payload"]["title"] for c in items if c["kind"] == "achievement"}
    assert titles == {"Primer reto"}  # en Libre no hay podio
