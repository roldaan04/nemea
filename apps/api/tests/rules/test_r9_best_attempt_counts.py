"""Regla R9 + decisión #3: el resultado de la participación es su mejor intento VALIDADO.

«Mejor» depende del reto: más repeticiones (`higher`) o menos tiempo (`lower`). Desde la Fase 4
solo cuentan los intentos que valida un revisor, con el valor que acepta (puede corregir el
declarado). Pendientes, rechazados y abandonados no cuentan.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import (
    last_attempt_id,
    play_attempt,
    reject,
    start,
    validate,
)
from tests.rules.conftest import Player


def _play_and_validate(
    client: TestClient, player: Player, reviewer: Player, pid: str, values: list[int]
) -> dict[str, object]:
    for value in values:
        played = play_attempt(client, player.headers, pid, value)
        assert validate(client, reviewer.headers, last_attempt_id(played)).status_code == 200
    final: dict[str, object] = client.get(f"/participations/{pid}", headers=player.headers).json()
    return final


def _free(client: TestClient, db_session: Session, player: Player, max_attempts: int) -> str:
    challenge = add_challenge(db_session, max_attempts=max_attempts)
    return str(start(client, player.headers, challenge.id, "free").json()["id"])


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
def test_the_best_validated_attempt_counts(
    *,
    client: TestClient,
    db_session: Session,
    player: Player,
    reviewer: Player,
    metric_kind: str,
    better: str,
    results: list[int],
    best: int,
) -> None:
    challenge = add_challenge(
        db_session, max_attempts=len(results), metric_kind=metric_kind, better=better
    )
    pid = start(client, player.headers, challenge.id, "free").json()["id"]

    final = _play_and_validate(client, player, reviewer, pid, results)

    assert final["best_result"] == best
    assert final["state"] == "completed"


def test_pending_attempts_do_not_count_yet(
    client: TestClient, db_session: Session, player: Player
) -> None:
    pid = _free(client, db_session, player, 1)

    final = play_attempt(client, player.headers, pid, 40)

    assert final["attempts"][0]["validation_status"] == "pending"
    assert final["best_result"] is None


def test_rejected_and_abandoned_attempts_never_count(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    pid = _free(client, db_session, player, 3)
    cheat = play_attempt(client, player.headers, pid, 99)
    reject(client, reviewer.headers, last_attempt_id(cheat), "No se ve la línea de 3 puntos.")
    play_attempt(client, player.headers, pid, None)

    final = _play_and_validate(client, player, reviewer, pid, [15])

    assert final["best_result"] == 15


def test_the_reviewers_corrected_value_is_the_one_that_counts(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    pid = _free(client, db_session, player, 1)
    played = play_attempt(client, player.headers, pid, 50)

    validate(client, reviewer.headers, last_attempt_id(played), value=44)
    final = client.get(f"/participations/{pid}", headers=player.headers).json()

    assert final["best_result"] == 44
    assert final["attempts"][0]["result_value"] == 50
    assert final["attempts"][0]["validated_value"] == 44


def test_a_zero_result_is_a_valid_result(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    pid = _free(client, db_session, player, 1)

    assert _play_and_validate(client, player, reviewer, pid, [0])["best_result"] == 0
