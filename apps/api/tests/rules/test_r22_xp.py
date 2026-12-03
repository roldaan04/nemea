"""Regla R22 + decisión #9: XP.

- 50 XP base por participación con algún intento validado (Liga o Libre), una vez.
- Liga: bonus por puesto (1.º +50, 2.º +35, 3.º +25, top 10 % +15, top 50 % +5), con el puesto
  final del grupo al cerrar la semana (economy-v2, ADR 0009), como los diamantes.
- Fin de temporada: 1.º 1.000, top 3 500, top 10 % 300, top 50 % 150, resto 50 (ver
  `tests/economy/test_season_end.py`).
"""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.economy.policy import league_position_xp, season_end_xp
from tests.challenges.factories import add_challenge
from tests.economy.support import assert_wallet_matches_ledger, settle, validated_entry
from tests.participations.support import last_attempt_id, play_attempt, start, validate
from tests.ranking.support import participation
from tests.rules.conftest import Player


@pytest.mark.parametrize(
    ("rank", "n", "xp"),
    [(1, 1, 50), (2, 2, 35), (3, 3, 25), (4, 40, 15), (10, 100, 15), (11, 100, 5), (50, 100, 5)],
)
def test_league_position_bonus(rank: int, n: int, xp: int) -> None:
    assert league_position_xp(rank, n) == xp


def test_no_position_bonus_below_the_top_half() -> None:
    assert league_position_xp(51, 100) == 0


@pytest.mark.parametrize(
    ("rank", "n", "xp"),
    [(1, 1, 1000), (2, 5, 500), (3, 3, 500), (10, 100, 300), (50, 100, 150), (51, 100, 50)],
)
def test_season_end_xp(rank: int, n: int, xp: int) -> None:
    assert season_end_xp(rank, n) == xp


def test_base_xp_once_per_participation_even_with_two_validations(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    challenge = add_challenge(db_session, max_attempts=2)
    pid = start(client, newcomer.headers, challenge.id, "free").json()["id"]
    for value in (10, 12):
        played = play_attempt(client, newcomer.headers, pid, value)
        assert validate(client, reviewer.headers, last_attempt_id(played)).status_code == 200

    assert participation(client, newcomer, pid)["xp_earned"] == 50
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_league_position_xp_uses_the_final_standings(
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    first, second = make_newcomer(), make_newcomer()

    entry = validated_entry(client, first, reviewer, challenge.id, 10)
    assert entry["xp_earned"] == 50  # la base, ya; el puesto, al cerrar la semana

    validated_entry(client, second, reviewer, challenge.id, 20)
    settle(db_session)
    assert participation(client, first, entry["id"])["xp_earned"] == 50 + 35
    assert_wallet_matches_ledger(db_session, first.id)
