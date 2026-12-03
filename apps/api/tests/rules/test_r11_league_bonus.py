"""Regla R11 + decisión #7: bonus semanal de Liga reservado.

- Cada semana de Liga hay 450 monedas de bonus, aparte de las monedas generales.
- Entrar en Liga se cobra del bonus, nunca de las monedas generales.
- Lo que sobra caduca el lunes y no paga Libres.
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.economy.support import NEXT_WEDNESDAY, assert_wallet_matches_ledger, reasons, wallet
from tests.participations.support import new_key, start
from tests.rules.conftest import Clock, Player


def test_league_entry_is_paid_from_the_bonus_not_from_coins(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    challenge = add_challenge(db_session, entry_cost_coins=150)
    before = wallet(client, newcomer)
    assert (before["league_bonus_total"], before["league_bonus_remaining"]) == (450, 450)

    assert start(client, newcomer.headers, challenge.id, "league").status_code == 201

    after = wallet(client, newcomer)
    assert after["coins"] == 500
    assert after["league_bonus_remaining"] == 300
    assert reasons(client, newcomer, "coins_league_bonus") == [
        ("league_entry", -150),
        ("league_weekly_bonus", 450),
    ]
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_three_league_entries_fit_in_the_bonus(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    for _ in range(3):
        challenge = add_challenge(db_session, entry_cost_coins=150)
        assert start(client, newcomer.headers, challenge.id, "league").status_code == 201

    body = wallet(client, newcomer)
    assert (body["coins"], body["league_bonus_remaining"]) == (500, 0)


def test_a_retried_request_charges_once(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    challenge = add_challenge(db_session, entry_cost_coins=150)
    key = new_key()
    first = start(client, newcomer.headers, challenge.id, "league", key=key)
    again = start(client, newcomer.headers, challenge.id, "league", key=key)

    assert first.json()["id"] == again.json()["id"]
    assert wallet(client, newcomer)["league_bonus_remaining"] == 300


def test_leftover_bonus_expires_on_monday(
    client: TestClient, db_session: Session, newcomer: Player, clock: Clock
) -> None:
    assert (
        start(client, newcomer.headers, add_challenge(db_session).id, "league").status_code == 201
    )
    assert wallet(client, newcomer)["league_bonus_remaining"] == 350

    clock.now = NEXT_WEDNESDAY
    assert wallet(client, newcomer)["league_bonus_remaining"] == 450  # nuevo bonus, sin arrastre
    assert (
        start(client, newcomer.headers, add_challenge(db_session).id, "league").status_code == 201
    )

    assert wallet(client, newcomer)["league_bonus_remaining"] == 350
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_the_bonus_never_pays_free_challenges(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    expensive = add_challenge(db_session, entry_cost_coins=600)  # más que las 500 monedas

    response = start(client, newcomer.headers, expensive.id, "free")

    assert response.status_code == 409
    assert response.json()["code"] == "insufficient_coins"
    assert wallet(client, newcomer)["league_bonus_remaining"] == 450
