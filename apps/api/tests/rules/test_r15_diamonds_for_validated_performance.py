"""Regla R15 + R16 (economy-v2, ADR 0009, decisiones del 2026-12-03): diamantes por rendimiento.

- Se reparten al CERRAR la semana de Liga (lunes + 24 h), no al validar: el grupo puede cambiar y
  los diamantes, una vez gastados, no se pueden quitar.
- Liga: mínimo del reto + extra según los puntos finales del grupo (120 → máximo).
- Libre: puesto entre todos los resultados validados del reto, con un tope semanal por persona.
- Tras el cierre, una validación tardía cobra lo suyo y solo sube: nadie pierde lo cobrado.
- Sin validación no hay diamantes. El cierre es idempotente.
"""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.economy.policy import CURRENT_ECONOMY, performance_diamonds
from app.modules.economy.settlement import WeekNotSettleableError, settle_week
from tests.challenges.factories import add_challenge
from tests.economy.support import (
    MADRID,
    NEXT_WEDNESDAY,
    WEEK_CLOSES_AT,
    assert_wallet_matches_ledger,
    reasons,
    settle,
    validated_entry,
    wallet,
)
from tests.participations.support import THIS_WEEK, last_attempt_id, validate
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
    settle(db_session)
    assert participation(client, newcomer, played["id"])["diamonds_earned"] == 0


def test_league_diamonds_wait_for_the_final_standings(
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session, diamonds_min=10, diamonds_max=50)
    first, second = make_newcomer(), make_newcomer()

    entry = validated_entry(client, first, reviewer, challenge.id, 20)
    assert entry["league_points"] == 120  # va 1.º, pero aún no cobra
    assert entry["diamonds_earned"] == 0
    assert entry["rewards_settle_at"] == "2026-12-07T23:00:00Z"
    assert entry["rewards_settled"] is False
    assert wallet(client, first)["diamonds"] == 0

    validated_entry(client, second, reviewer, challenge.id, 30)  # le adelanta antes del cierre
    assert settle(db_session) == [THIS_WEEK]

    final = participation(client, first, entry["id"])
    assert (final["league_points"], final["diamonds_earned"], final["rewards_settled"]) == (
        110,
        47,
        True,
    )
    assert reasons(client, first, "diamonds") == [("league_diamonds", 47)]  # sin +50/−3
    assert_wallet_matches_ledger(db_session, first.id)


def test_the_week_cannot_close_before_monday_plus_the_margin(db_session: Session) -> None:
    with pytest.raises(WeekNotSettleableError):
        settle_week(
            db_session,
            THIS_WEEK,
            now=WEEK_CLOSES_AT - CURRENT_ECONOMY.settlement_delay,
            business_timezone=MADRID,
        )


def test_closing_twice_pays_once(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 20)

    assert settle(db_session) == [THIS_WEEK]
    assert settle(db_session) == []
    assert settle_week(db_session, THIS_WEEK, now=WEEK_CLOSES_AT, business_timezone=MADRID) == 0
    assert reasons(client, newcomer, "diamonds") == [("league_diamonds", 50)]


def test_after_the_close_late_validations_only_add(
    *,
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
    clock: Clock,
) -> None:
    challenge = add_challenge(db_session, diamonds_min=10, diamonds_max=50)
    early, late = make_newcomer(), make_newcomer()
    entry = validated_entry(client, early, reviewer, challenge.id, 20)
    pending = league_entry(client, late, challenge.id, 40)
    settle(db_session)
    assert participation(client, early, entry["id"])["diamonds_earned"] == 50

    clock.now = NEXT_WEDNESDAY  # se valida tras el cierre y queda 1.º
    assert validate(client, reviewer.headers, last_attempt_id(pending)).status_code == 200

    assert participation(client, late, pending["id"])["diamonds_earned"] == 50
    assert participation(client, early, entry["id"])["diamonds_earned"] == 50  # no baja
    assert_wallet_matches_ledger(db_session, early.id)
    assert_wallet_matches_ledger(db_session, late.id)


def test_free_diamonds_are_paid_at_the_close_by_percentile(
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session, diamonds_min=10, diamonds_max=50)
    athlete, rival = make_newcomer(), make_newcomer()

    solo = validated_entry(client, athlete, reviewer, challenge.id, 20, mode="free")
    beaten = validated_entry(client, rival, reviewer, challenge.id, 10, mode="free")
    assert (solo["diamonds_earned"], beaten["diamonds_earned"]) == (0, 0)

    settle(db_session)

    assert participation(client, athlete, solo["id"])["diamonds_earned"] == 50  # 1.º de 2
    assert participation(client, rival, beaten["id"])["diamonds_earned"] == 47  # 2.º de 2
    assert_wallet_matches_ledger(db_session, rival.id)


def test_free_diamonds_have_a_weekly_cap(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    """Cinco Libres de 50 💎 en una semana: se cobran hasta el tope (R16), por orden de entrada
    (aquí todas comparten instante, así que solo se comprueba el reparto)."""
    entries = [
        validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 5, mode="free")
        for _ in range(5)
    ]
    settle(db_session)

    earned = [participation(client, newcomer, e["id"])["diamonds_earned"] for e in entries]
    cap = CURRENT_ECONOMY.free_weekly_diamond_cap
    assert sum(earned) == cap == 200
    assert sorted(earned) == [0, 50, 50, 50, 50]
    assert wallet(client, newcomer)["diamonds"] == cap


def test_league_diamonds_do_not_count_against_the_free_cap(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    for _ in range(3):
        validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 5)
    for _ in range(4):
        validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 5, mode="free")
    settle(db_session)

    assert wallet(client, newcomer)["diamonds"] == 3 * 50 + 200
