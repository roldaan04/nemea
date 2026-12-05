"""Regla R12 (anti pay-to-win): las monedas nunca compran puntos, diamantes, XP ni puesto.

Dos jugadores con el mismo resultado ganan lo mismo aunque uno tenga muchas más monedas, y ningún
endpoint del usuario puede escribir saldos.
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge
from tests.economy.support import settle, validated_entry, wallet
from tests.participations.conftest import Player
from tests.participations.support import add_profile
from tests.ranking.support import participation


def test_coins_do_not_change_what_a_result_earns(
    client: TestClient,
    db_session: Session,
    auth_headers: AuthHeaders,
    reviewer: Player,
) -> None:
    rich_id = add_profile(db_session, coins=1_000_000)
    poor_id = add_profile(db_session, coins=None)
    rich, poor = Player(rich_id, auth_headers(rich_id)), Player(poor_id, auth_headers(poor_id))
    challenge = add_challenge(db_session)

    rich_entry = validated_entry(client, rich, reviewer, challenge.id, 25)
    poor_entry = validated_entry(client, poor, reviewer, challenge.id, 25)
    settle(db_session)
    rich_entry = participation(client, rich, rich_entry["id"])
    poor_entry = participation(client, poor, poor_entry["id"])

    fields = ("league_points", "league_rank", "xp_earned", "diamonds_earned")
    assert (
        [rich_entry[f] for f in fields]
        == [poor_entry[f] for f in fields]
        == [
            120,
            1,
            100,
            50,
        ]
    )
    assert wallet(client, rich)["diamonds"] == wallet(client, poor)["diamonds"]
    assert wallet(client, rich)["xp"] == wallet(client, poor)["xp"]


def test_no_user_endpoint_writes_balances(app: FastAPI) -> None:
    writes = {
        (method, path)
        for path, item in app.openapi()["paths"].items()
        for method in item
        if path.startswith("/me") and method in {"post", "put", "patch", "delete"}
    }
    assert writes <= {
        ("post", "/me/profile"),
        ("patch", "/me"),
        ("delete", "/me"),
        ("post", "/me/celebrations/{celebration_id}/seen"),
        # Fase 7: invitación, avisos y dispositivos; ninguno toca saldos ni puntos.
        ("post", "/me/invite-code/rotate"),
        ("post", "/me/activity/read"),
        ("post", "/me/push-tokens"),
        ("delete", "/me/push-tokens/{token}"),
        # Decisión #31: preferencias de avisos; no tocan saldos ni puntos.
        ("put", "/me/notification-preferences"),
    }
