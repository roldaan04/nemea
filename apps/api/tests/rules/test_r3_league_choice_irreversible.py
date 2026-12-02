"""Regla R3 + decisión #2: el hueco de Liga se gasta al confirmar y no se puede deshacer.

Si la semana termina sin intentos, el hueco se pierde (la participación queda `expired`).
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import NEXT_MONDAY_UTC, start
from tests.rules.conftest import Clock, Player


def test_the_slot_is_used_on_confirmation_even_without_attempts(
    client: TestClient, db_session: Session, player: Player
) -> None:
    created = start(client, player.headers, add_challenge(db_session).id, "league").json()

    week = client.get("/league/week", headers=player.headers).json()

    assert week["slots_used"] == 1
    assert week["slots"][0]["participation"]["id"] == created["id"]
    assert created["state"] == "active"


def test_a_league_choice_cannot_be_undone(
    client: TestClient, db_session: Session, player: Player
) -> None:
    created = start(client, player.headers, add_challenge(db_session).id, "league").json()

    response = client.delete(f"/participations/{created['id']}", headers=player.headers)

    assert response.status_code == 405
    assert client.get("/league/week", headers=player.headers).json()["slots_used"] == 1


def test_an_unused_slot_is_lost_when_the_week_ends(
    client: TestClient, db_session: Session, player: Player, clock: Clock
) -> None:
    created = start(client, player.headers, add_challenge(db_session).id, "league").json()

    clock.now = NEXT_MONDAY_UTC
    fetched = client.get(f"/participations/{created['id']}", headers=player.headers).json()
    active = client.get("/participations?state=active", headers=player.headers).json()

    assert fetched["state"] == "expired"
    assert active["items"] == []


def test_the_same_challenge_cannot_be_league_twice_in_a_week(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)
    first = start(client, player.headers, challenge.id, "league").json()

    second = start(client, player.headers, challenge.id, "league")

    assert second.status_code == 409
    assert second.json()["code"] == "league_challenge_already_used"
    assert second.json()["details"]["participation_id"] == first["id"]
