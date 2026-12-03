"""Regla R15 + decisiones del 2026-12-03 (#8): diamantes por rendimiento validado.

- Liga: mínimo del reto + extra según los puntos del grupo (120 → máximo). Se ajustan con
  asientos +/− mientras el grupo cambia, hasta que se congela la temporada.
- Libre: percentil frente a todos los resultados validados del reto, sin tope diario. Solo suben.
- Sin validación no hay diamantes.
"""

from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.economy.policy import performance_diamonds
from tests.challenges.factories import add_challenge
from tests.economy.support import assert_wallet_matches_ledger, reasons, validated_entry
from tests.participations.support import last_attempt_id, validate
from tests.ranking.support import league_entry, participation
from tests.rules.conftest import Clock, Player


@pytest.mark.parametrize(
    ("points", "expected"), [(120, 50), (110, 47), (105, 45), (10, 13), (1, 10)]
)
def test_performance_diamonds_interpolate_between_min_and_max(points: int, expected: int) -> None:
    assert performance_diamonds(points, 10, 50, 120) == expected


def test_no_diamonds_without_validation(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    played = league_entry(client, newcomer, add_challenge(db_session).id, 30)
    assert participation(client, newcomer, played["id"])["diamonds_earned"] == 0


def test_league_diamonds_follow_the_group_until_the_season_freezes(
    *,
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
    clock: Clock,
) -> None:
    challenge = add_challenge(db_session, diamonds_min=10, diamonds_max=50)
    first, second, late = make_newcomer(), make_newcomer(), make_newcomer()

    entry = validated_entry(client, first, reviewer, challenge.id, 20)
    assert entry["diamonds_earned"] == 50  # solo en el grupo: 120 puntos

    validated_entry(client, second, reviewer, challenge.id, 30)  # le adelanta
    assert participation(client, first, entry["id"])["diamonds_earned"] == 47  # 110 puntos
    assert ("league_diamonds", 50) in reasons(client, first, "diamonds")
    assert ("league_diamonds", -3) in reasons(client, first, "diamonds")
    assert_wallet_matches_ledger(db_session, first.id)

    pending = league_entry(client, late, challenge.id, 40)
    clock.now = datetime(2027, 1, 2, 11, tzinfo=UTC)  # diciembre congelado
    assert validate(client, reviewer.headers, last_attempt_id(pending)).status_code == 200

    assert participation(client, first, entry["id"])["diamonds_earned"] == 47
    assert participation(client, late, pending["id"])["diamonds_earned"] == 0


def test_free_diamonds_by_percentile_only_go_up(
    *,
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session, diamonds_min=10, diamonds_max=50, max_attempts=2)
    athlete, rival = make_newcomer(), make_newcomer()

    solo = validated_entry(client, athlete, reviewer, challenge.id, 20, mode="free")
    assert solo["diamonds_earned"] == 50  # único resultado del reto

    beaten = validated_entry(client, rival, reviewer, challenge.id, 10, mode="free")
    assert beaten["diamonds_earned"] == 47  # 2.º de 2 → 110 puntos
    assert participation(client, athlete, solo["id"])["diamonds_earned"] == 50
    assert_wallet_matches_ledger(db_session, rival.id)


def test_no_daily_cap_on_free_diamonds(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    earned = [
        validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 5, mode="free")[
            "diamonds_earned"
        ]
        for _ in range(4)
    ]
    assert earned == [50, 50, 50, 50]
