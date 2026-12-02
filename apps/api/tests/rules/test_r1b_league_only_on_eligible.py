"""Regla R1b: solo los retos con `league_eligible = true` se juegan como Liga (decisión #22)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import start
from tests.rules.conftest import Player


def test_league_on_a_solo_free_challenge_is_rejected_without_using_a_slot(
    client: TestClient, db_session: Session, player: Player
) -> None:
    solo_free = add_challenge(db_session, league_eligible=False)

    response = start(client, player.headers, solo_free.id, "league")

    assert response.status_code == 422
    assert response.json()["code"] == "challenge_not_league_eligible"
    week = client.get("/league/week", headers=player.headers).json()
    assert week["slots_used"] == 0


def test_a_solo_free_challenge_can_still_be_played_as_free(
    client: TestClient, db_session: Session, player: Player
) -> None:
    solo_free = add_challenge(db_session, league_eligible=False)

    response = start(client, player.headers, solo_free.id, "free")

    assert response.status_code == 201
    assert response.json()["mode"] == "free"


def test_availability_explains_why_league_is_not_possible(
    client: TestClient, db_session: Session, player: Player
) -> None:
    solo_free = add_challenge(db_session, league_eligible=False)

    body = client.get(f"/challenges/{solo_free.id}/availability", headers=player.headers).json()

    assert body["league"] == {"available": False, "reason": "not_eligible"}
    assert body["free"] == {"available": True, "reason": None}
