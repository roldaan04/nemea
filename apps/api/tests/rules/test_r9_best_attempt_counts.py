"""Regla R9 + decisión #3: el resultado de la participación es su mejor intento.

«Mejor» depende del reto: más repeticiones (`higher`) o menos tiempo (`lower`). En la Fase 3 el
resultado es manual y provisional; desde la Fase 4 solo contarán los intentos validados.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import play_attempt, start
from tests.rules.conftest import Player


@pytest.mark.parametrize(
    ("metric_kind", "better", "results", "best"),
    [
        ("count", "higher", [12, 30, 25], 30),
        ("count", "higher", [30, 12], 30),
        ("time", "lower", [12_400, 11_950, 12_100], 11_950),
        ("time", "lower", [11_950, 12_400], 11_950),
        ("count", "higher", [20, 20, 20], 20),
    ],
)
def test_the_best_attempt_counts(
    *,
    client: TestClient,
    db_session: Session,
    player: Player,
    metric_kind: str,
    better: str,
    results: list[int],
    best: int,
) -> None:
    challenge = add_challenge(
        db_session, max_attempts=len(results), metric_kind=metric_kind, better=better
    )
    pid = start(client, player.headers, challenge.id, "free").json()["id"]

    final = None
    for value in results:
        final = play_attempt(client, player.headers, pid, value)

    assert final is not None
    assert final["best_result"] == best
    assert final["state"] == "completed"


def test_abandoned_attempts_are_ignored(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = start(
        client, player.headers, add_challenge(db_session, max_attempts=3).id, "free"
    ).json()["id"]

    play_attempt(client, player.headers, pid, 15)
    play_attempt(client, player.headers, pid, None)
    final = play_attempt(client, player.headers, pid, 9)

    assert final["best_result"] == 15


def test_without_any_recorded_attempt_there_is_no_result(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = start(
        client, player.headers, add_challenge(db_session, max_attempts=1).id, "free"
    ).json()["id"]

    final = play_attempt(client, player.headers, pid, None)

    assert final["best_result"] is None


def test_a_zero_result_is_a_valid_result(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = start(
        client, player.headers, add_challenge(db_session, max_attempts=1).id, "free"
    ).json()["id"]

    assert play_attempt(client, player.headers, pid, 0)["best_result"] == 0
