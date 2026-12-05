"""Regla R7 + decisión del 2026-12-05: el intento cuenta desde que se graba.

- Dentro del intento, antes de pulsar «Grabar», salir lo libera: no cuenta y el siguiente vuelve a
  ser el mismo número (por si se entra sin querer).
- Desde que empieza la grabación (`POST /attempts/{id}/recording`), salir lo consume.
- Sin la marca de grabación no se puede subir vídeo ni registrar resultado: no hay forma de grabar
  «por fuera», ver que salió mal y salir gratis desde la app.
"""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import (
    VIDEO,
    begin_attempt,
    request_upload,
    start,
    start_recording,
)
from tests.rules.conftest import Player


def _participation(client: TestClient, db_session: Session, player: Player) -> str:
    challenge = add_challenge(db_session, max_attempts=2)
    return str(start(client, player.headers, challenge.id, "free").json()["id"])


def _abandon(client: TestClient, player: Player, attempt_id: str) -> Any:
    return client.post(f"/attempts/{attempt_id}/abandon", headers=player.headers)


def test_leaving_before_recording_frees_the_attempt(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = _participation(client, db_session, player)
    attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

    left = _abandon(client, player, attempt_id)
    again = begin_attempt(client, player.headers, pid).json()

    assert left.status_code == 200, left.json()
    assert left.json()["attempts"] == []
    assert left.json()["attempts_used"] == 0
    assert [a["number"] for a in again["attempts"]] == [1]
    assert again["attempts_used"] == 1
    # Repetir la salida de un intento ya liberado: ya no existe.
    assert _abandon(client, player, attempt_id).status_code == 404


def test_once_recording_starts_leaving_uses_the_attempt(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = _participation(client, db_session, player)
    attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

    marked = start_recording(client, player.headers, attempt_id)
    repeated = start_recording(client, player.headers, attempt_id)
    left = _abandon(client, player, attempt_id).json()

    assert marked.status_code == repeated.status_code == 200
    assert marked.json()["attempts"][0]["recording_started_at"] is not None
    assert repeated.json() == marked.json()  # idempotente: no mueve la marca
    assert left["attempts"][0]["status"] == "abandoned"
    assert left["attempts_used"] == 1


def test_no_upload_or_result_without_starting_the_recording(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = _participation(client, db_session, player)
    attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

    upload = request_upload(client, player.headers, attempt_id, recorded=False)
    result = client.post(
        f"/attempts/{attempt_id}/result",
        json={"value": 10, "video": VIDEO},
        headers=player.headers,
    )

    assert (upload.status_code, upload.json()["code"]) == (409, "recording_not_started")
    assert (result.status_code, result.json()["code"]) == (409, "recording_not_started")
