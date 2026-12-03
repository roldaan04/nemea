"""Regla R11 (economy-v2, ADR 0009, decisión del 2026-12-03): monedas semanales.

- Cada semana de Liga se suman 450 monedas al saldo general, siempre (también las semanas en que
  no entras: se abonan al volver), desde la semana en que se creó el perfil.
- La entrada de Liga se cobra de esas mismas monedas, como la de los Libres: el saldo que ves es
  el que tienes. 450 cubren los 3 retos de Liga más caros: competir sigue siendo gratis.
- Sin monedas suficientes no se entra (`insufficient_coins`), tampoco en Liga.
- Abonar es idempotente: varias lecturas o peticiones a la vez no abonan dos veces.
"""

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.modules.economy.models import Wallet
from app.modules.economy.policy import CURRENT_ECONOMY
from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge
from tests.economy.support import NEXT_WEDNESDAY, assert_wallet_matches_ledger, reasons, wallet
from tests.participations.support import THIS_WEEK, add_profile, availability, new_key, start
from tests.rules.conftest import Clock, Player


def test_weekly_coins_land_in_the_general_balance(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    body = wallet(client, newcomer)

    assert body["coins"] == 500 + 450
    assert body["weekly_coins"] == CURRENT_ECONOMY.weekly_coins == 450
    assert body["weekly_coins_next_at"] == "2026-12-06T23:00:00Z"  # lunes 00:00 en Madrid
    assert reasons(client, newcomer, "coins") == [("weekly_coins", 450), ("welcome", 500)]
    wallet(client, newcomer)  # otra lectura no vuelve a abonar
    assert wallet(client, newcomer)["coins"] == 950
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_league_entry_is_paid_from_the_coins(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    challenge = add_challenge(db_session, entry_cost_coins=150)

    assert start(client, newcomer.headers, challenge.id, "league").status_code == 201

    assert wallet(client, newcomer)["coins"] == 950 - 150
    assert ("league_entry", -150) in reasons(client, newcomer, "coins")
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_the_weekly_coins_cover_three_league_entries(
    client: TestClient, db_session: Session, auth_headers: AuthHeaders, clock: Clock
) -> None:
    """Partiendo de 0 monedas, las 450 de la semana bastan para los 3 retos de Liga más caros."""
    user_id = add_profile(db_session, coins=0)
    db_session.execute(
        update(Wallet)
        .where(Wallet.user_id == user_id)
        .values(weekly_coins_through=THIS_WEEK - timedelta(days=7))
    )
    headers = auth_headers(user_id)
    for _ in range(3):
        challenge = add_challenge(db_session, entry_cost_coins=150)
        assert start(client, headers, challenge.id, "league").status_code == 201

    body = client.get("/me/wallet", headers=headers).json()
    assert body["coins"] == 0


def test_weeks_away_are_paid_when_you_come_back(
    client: TestClient, db_session: Session, newcomer: Player, clock: Clock
) -> None:
    assert wallet(client, newcomer)["coins"] == 950
    clock.now = NEXT_WEDNESDAY + timedelta(days=14)  # tres semanas después

    assert wallet(client, newcomer)["coins"] == 950 + 3 * 450
    weekly = [r for r in reasons(client, newcomer, "coins") if r[0] == "weekly_coins"]
    assert len(weekly) == 4
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_a_retried_request_charges_once(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    challenge = add_challenge(db_session, entry_cost_coins=150)
    key = new_key()
    first = start(client, newcomer.headers, challenge.id, "league", key=key)
    again = start(client, newcomer.headers, challenge.id, "league", key=key)

    assert first.json()["id"] == again.json()["id"]
    assert wallet(client, newcomer)["coins"] == 800


def test_without_enough_coins_league_is_refused_too(
    client: TestClient, db_session: Session, newcomer: Player
) -> None:
    expensive = add_challenge(db_session, entry_cost_coins=1000)  # más que 950

    assert availability(client, newcomer.headers, expensive.id)["league"] == {
        "available": False,
        "reason": "insufficient_coins",
    }
    response = start(client, newcomer.headers, expensive.id, "league")

    assert response.status_code == 409
    assert response.json()["code"] == "insufficient_coins"
    assert wallet(client, newcomer)["coins"] == 950
