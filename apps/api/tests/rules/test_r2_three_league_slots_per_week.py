"""Regla R2: exactamente 3 huecos de Liga por semana, iguales para todos.

No se compran ni se regalan: no existe ningún endpoint que los cambie.
"""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.participations.models import Participation
from tests.challenges.factories import add_challenge
from tests.participations.support import NEXT_MONDAY_UTC, WEEK_START, new_key, start
from tests.rules.conftest import Clock, Player


def test_three_slots_and_the_fourth_is_rejected(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenges = [add_challenge(db_session) for _ in range(4)]

    slots = [start(client, player.headers, c.id, "league").json()["slot"] for c in challenges[:3]]
    fourth = start(client, player.headers, challenges[3].id, "league")

    assert sorted(slots) == [1, 2, 3]
    assert fourth.status_code == 409
    assert fourth.json()["code"] == "league_slots_exhausted"
    assert fourth.json()["details"]["slots_total"] == 3
    week = client.get("/league/week", headers=player.headers).json()
    assert (week["slots_total"], week["slots_used"]) == (3, 3)


def test_free_participations_never_use_slots(
    client: TestClient, db_session: Session, player: Player
) -> None:
    for _ in range(4):
        assert (
            start(client, player.headers, add_challenge(db_session).id, "free").status_code == 201
        )

    assert client.get("/league/week", headers=player.headers).json()["slots_used"] == 0


def test_slots_reset_when_the_league_week_changes(
    client: TestClient, db_session: Session, player: Player, clock: Clock
) -> None:
    for _ in range(3):
        start(client, player.headers, add_challenge(db_session).id, "league")

    clock.now = NEXT_MONDAY_UTC
    week = client.get("/league/week", headers=player.headers).json()
    response = start(client, player.headers, add_challenge(db_session).id, "league")

    assert week["slots_used"] == 0
    assert response.status_code == 201
    assert response.json()["slot"] == 1


def test_each_user_has_their_own_three_slots(
    client: TestClient,
    db_session: Session,
    player: Player,
    make_player: Callable[[], Player],
) -> None:
    other = make_player()
    challenges = [add_challenge(db_session) for _ in range(3)]
    for c in challenges:
        start(client, player.headers, c.id, "league")

    for c in challenges:
        assert start(client, other.headers, c.id, "league").status_code == 201


def test_the_database_rejects_a_fourth_slot_even_if_the_code_failed(
    db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)
    db_session.add(
        Participation(
            user_id=player.id,
            challenge_id=challenge.id,
            mode="league",
            league_week_start=WEEK_START,
            slot=4,
            closes_at=NEXT_MONDAY_UTC,
            max_attempts=1,
            metric_kind="count",
            better="higher",
            idempotency_key=new_key(),
        )
    )

    try:
        db_session.flush()
    except IntegrityError:
        db_session.rollback()
    else:
        raise AssertionError("La BD aceptó un cuarto hueco")
