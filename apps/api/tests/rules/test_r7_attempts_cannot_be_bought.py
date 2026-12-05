"""Regla R7: los intentos no se compran ni se amplían. Cada reto define los suyos (R6).

Un intento cuenta como gastado desde que empieza a grabarse, aunque no se registre (antitrampas;
antes de grabar se puede salir sin perderlo: `test_r7_attempt_counts_from_recording.py`).
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import begin_attempt, play_attempt, start
from tests.rules.conftest import Player


def test_no_attempt_beyond_the_challenge_limit(
    client: TestClient, db_session: Session, player: Player
) -> None:
    participation = start(
        client, player.headers, add_challenge(db_session, max_attempts=2).id, "free"
    )
    pid = participation.json()["id"]
    play_attempt(client, player.headers, pid, 10)
    play_attempt(client, player.headers, pid, 12)

    third = begin_attempt(client, player.headers, pid)

    assert third.status_code == 409
    assert third.json()["code"] == "attempt_limit_reached"
    assert third.json()["details"]["max_attempts"] == 2


def test_an_abandoned_attempt_still_counts(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = start(
        client, player.headers, add_challenge(db_session, max_attempts=1).id, "free"
    ).json()["id"]

    final = play_attempt(client, player.headers, pid, None)

    assert final["attempts_used"] == 1
    assert final["state"] == "completed"
    assert begin_attempt(client, player.headers, pid).json()["code"] == "attempt_limit_reached"


def test_there_is_no_endpoint_to_get_more_attempts(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = start(client, player.headers, add_challenge(db_session).id, "free").json()["id"]

    for method, path in [
        ("PATCH", f"/participations/{pid}"),
        ("PUT", f"/participations/{pid}"),
        ("POST", f"/participations/{pid}/extra-attempts"),
    ]:
        response = client.request(method, path, json={"max_attempts": 9}, headers=player.headers)
        assert response.status_code in {404, 405}, (method, path)

    assert client.get(f"/participations/{pid}", headers=player.headers).json()["max_attempts"] == 2
