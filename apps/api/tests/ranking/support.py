"""Utilidades de tests de puntos y rankings."""

import uuid
from typing import Any

from fastapi.testclient import TestClient

from tests.participations.conftest import Player
from tests.participations.support import last_attempt_id, play_attempt, start, validate


def league_entry(
    client: TestClient, player: Player, challenge_id: uuid.UUID, value: int | None
) -> dict[str, Any]:
    """Participación de Liga con un intento registrado (`value`); sin validar."""
    created = start(client, player.headers, challenge_id, "league")
    assert created.status_code == 201, created.json()
    played: dict[str, Any] = play_attempt(client, player.headers, created.json()["id"], value)
    return played


def validated_league_entry(
    client: TestClient, player: Player, reviewer: Player, challenge_id: uuid.UUID, value: int
) -> str:
    """Participación de Liga con un intento validado. Devuelve su id."""
    played = league_entry(client, player, challenge_id, value)
    response = validate(client, reviewer.headers, last_attempt_id(played))
    assert response.status_code == 200, response.json()
    return str(played["id"])


def participation(client: TestClient, player: Player, participation_id: str) -> dict[str, Any]:
    body: dict[str, Any] = client.get(
        f"/participations/{participation_id}", headers=player.headers
    ).json()
    return body
