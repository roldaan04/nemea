"""Regla R23 + decisión #9: niveles acumulativos derivados de la XP.

El nivel `n` exige `100 · n · (n − 1) / 2` XP. Subir de nivel deja UNA celebración con el nivel de
partida, el de llegada y la XP ganada (aunque se suban varios de golpe).
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.economy.levels import level_for, progress_for, xp_for_level
from tests.challenges.factories import add_challenge
from tests.economy.support import validated_entry, wallet
from tests.rules.conftest import Player


@pytest.mark.parametrize(
    ("level", "xp"), [(1, 0), (2, 100), (3, 300), (4, 600), (5, 1000), (10, 4500)]
)
def test_level_thresholds(level: int, xp: int) -> None:
    assert xp_for_level(level) == xp
    assert level_for(xp) == level
    assert level_for(xp - 1) == max(level - 1, 1)


@pytest.mark.parametrize("xp", [-5, 0, 99])
def test_everyone_starts_at_level_one(xp: int) -> None:
    assert level_for(xp) == 1


def test_level_is_monotonic_for_large_xp() -> None:
    levels = [level_for(xp) for xp in range(0, 200_000, 37)]
    assert levels == sorted(levels)


def test_progress_bounds() -> None:
    progress = progress_for(450)
    assert (progress.level, progress.level_xp, progress.next_level_xp) == (3, 300, 600)


def test_invalid_level() -> None:
    with pytest.raises(ValueError, match="Nivel no válido"):
        xp_for_level(0)


def test_crossing_a_threshold_leaves_a_level_up_celebration(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)

    body = wallet(client, newcomer)
    # 50 base + logros «Primer reto» (50) y «Primer podio» (100). El puesto llega al cerrar.
    assert (body["xp"], body["level"], body["level_xp"], body["next_level_xp"]) == (
        200,
        2,
        100,
        300,
    )
    celebrations = client.get("/me/celebrations", headers=newcomer.headers).json()["items"]
    level_ups = [c["payload"] for c in celebrations if c["kind"] == "level_up"]
    # Toda la XP de la validación, también la base asentada antes que los logros.
    assert level_ups == [{"from_level": 1, "level": 2, "xp_gained": 200}]


def test_jumping_several_levels_is_one_celebration_from_the_old_level(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    """Sin ver la primera subida, otra validación la amplía: «del 1 al 3» con toda la XP."""
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)  # 200 XP
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)  # +50 base

    assert wallet(client, newcomer)["level"] == 2
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)  # 300 → nivel 3

    celebrations = client.get("/me/celebrations", headers=newcomer.headers).json()["items"]
    level_ups = [c["payload"] for c in celebrations if c["kind"] == "level_up"]
    assert level_ups == [{"from_level": 1, "level": 3, "xp_gained": 300}]
