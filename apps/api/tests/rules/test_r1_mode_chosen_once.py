"""Regla R1 (nemea-producto): el reto se juega en LIGA o LIBRE y se elige antes del primer intento.

La modalidad se fija al crear la participación y no hay ninguna vía para cambiarla.
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import start
from tests.rules.conftest import Player


def test_the_mode_is_fixed_when_the_participation_is_created(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)

    created = start(client, player.headers, challenge.id, "league").json()

    assert created["mode"] == "league"
    fetched = client.get(f"/participations/{created['id']}", headers=player.headers).json()
    assert fetched["mode"] == "league"


def test_there_is_no_way_to_change_the_mode(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)
    created = start(client, player.headers, challenge.id, "league").json()
    url = f"/participations/{created['id']}"

    for method in ("PATCH", "PUT", "DELETE"):
        response = client.request(method, url, json={"mode": "free"}, headers=player.headers)
        assert response.status_code == 405, method

    assert client.get(url, headers=player.headers).json()["mode"] == "league"


def test_the_mode_must_be_league_or_free(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)

    response = start(client, player.headers, challenge.id, "premium")

    assert response.status_code == 422
