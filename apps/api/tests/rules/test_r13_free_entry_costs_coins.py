"""Regla R13: un reto Libre cuesta sus monedas de entrada (monedas generales)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.economy.support import assert_wallet_matches_ledger, reasons, wallet
from tests.participations.support import new_key, start
from tests.rules.conftest import Player


def test_free_entry_charges_the_challenge_cost(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    challenge = add_challenge(db_session, entry_cost_coins=120)
    key = new_key()

    assert start(client, newcomer.headers, challenge.id, "free", key=key).status_code == 201
    assert start(client, newcomer.headers, challenge.id, "free", key=key).status_code in {200, 201}

    assert wallet(client, newcomer)["coins"] == 380  # el reintento no cobra dos veces
    assert reasons(client, newcomer, "coins") == [("free_entry", -120), ("welcome", 500)]
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_without_enough_coins_the_free_entry_is_refused(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    challenge = add_challenge(db_session, entry_cost_coins=501)

    availability = client.get(
        f"/challenges/{challenge.id}/availability", headers=newcomer.headers
    ).json()
    response = start(client, newcomer.headers, challenge.id, "free")

    assert availability["free"] == {"available": False, "reason": "insufficient_coins"}
    assert (availability["entry_cost_coins"], availability["coins"]) == (501, 500)
    assert response.status_code == 409
    assert response.json()["details"] == {"cost": 501, "balance": 500}
    assert client.get("/participations", headers=newcomer.headers).json()["items"] == []
    assert wallet(client, newcomer)["coins"] == 500
