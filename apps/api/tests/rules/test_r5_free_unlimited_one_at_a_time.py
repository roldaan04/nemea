"""Regla R5 + decisión #10: los Libres son ilimitados, sin huecos, pero uno abierto por reto.

Que no dan puntos de ranking se protege en la Fase 5 (puntuación).
"""

from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.modules.participations.models import Participation
from tests.challenges.factories import add_challenge
from tests.participations.support import start
from tests.rules.conftest import Player


def test_a_second_open_free_participation_of_the_same_challenge_is_rejected(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)
    first = start(client, player.headers, challenge.id, "free").json()

    second = start(client, player.headers, challenge.id, "free")

    assert second.status_code == 409
    assert second.json()["code"] == "free_participation_active"
    assert second.json()["details"]["participation_id"] == first["id"]


def test_after_finishing_a_free_participation_another_can_start(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)
    first = start(client, player.headers, challenge.id, "free").json()
    # Terminada (todos sus intentos usados): lo hará el servicio de intentos (Bloque 2).
    db_session.execute(
        update(Participation)
        .where(Participation.id == first["id"])
        .values(completed_at=datetime(2026, 12, 2, 12, tzinfo=UTC))
    )

    again = start(client, player.headers, challenge.id, "free")

    assert again.status_code == 201
    assert again.json()["id"] != first["id"]


def test_free_participations_of_different_challenges_can_be_open_at_once(
    client: TestClient, db_session: Session, player: Player
) -> None:
    responses = [
        start(client, player.headers, add_challenge(db_session).id, "free") for _ in range(5)
    ]

    assert [r.status_code for r in responses] == [201] * 5


def test_free_participations_do_not_expire_with_the_league_week(
    client: TestClient, db_session: Session, player: Player
) -> None:
    created = start(client, player.headers, add_challenge(db_session).id, "free").json()

    assert created["closes_at"] is None
    assert created["slot"] is None
    assert created["state"] == "active"


def test_league_and_free_of_the_same_challenge_can_coexist(
    client: TestClient, db_session: Session, player: Player
) -> None:
    challenge = add_challenge(db_session)

    league = start(client, player.headers, challenge.id, "league")
    free = start(client, player.headers, challenge.id, "free")

    assert (league.status_code, free.status_code) == (201, 201)
    body = client.get(f"/challenges/{challenge.id}/availability", headers=player.headers).json()
    assert {p["mode"] for p in body["open_participations"]} == {"league", "free"}
