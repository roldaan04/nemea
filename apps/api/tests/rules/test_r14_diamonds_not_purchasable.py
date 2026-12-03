"""Regla R14: los diamantes no se compran; solo nacen del rendimiento validado y de logros."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.ranking.models import LedgerEntry
from tests.challenges.factories import add_challenge
from tests.economy.support import validated_entry
from tests.rules.conftest import Player

DIAMOND_REASONS = {"league_diamonds", "free_diamonds", "achievement"}


def test_every_diamond_entry_comes_from_performance_or_an_achievement(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10, mode="free")

    found = set(
        db_session.scalars(select(LedgerEntry.reason).where(LedgerEntry.asset == "diamonds"))
    )
    assert found
    assert found <= DIAMOND_REASONS


def test_paths_never_mention_buying_diamonds(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    assert not [p for p in paths if "diamond" in p or "purchase" in p or "shop" in p]
