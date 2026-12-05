"""API de intentos: ciclo de vida, cierre de semana, idempotencia, cotas y aislamiento."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.participations.models import Attempt
from tests.challenges.factories import add_challenge
from tests.participations.conftest import Clock, Player
from tests.participations.support import (
    NEXT_MONDAY_UTC,
    WEDNESDAY,
    begin_attempt,
    new_key,
    play_attempt,
    record,
    start,
    start_recording,
)


def _participation(
    client: TestClient, db_session: Session, player: Player, mode: str = "free", **challenge: object
) -> str:
    created = start(client, player.headers, add_challenge(db_session, **challenge).id, mode)
    assert created.status_code == 201, created.text
    return str(created.json()["id"])


class TestLifecycle:
    def test_server_times_are_recorded_on_start_and_on_submit(
        self, client: TestClient, db_session: Session, player: Player, clock: Clock
    ) -> None:
        pid = _participation(client, db_session, player)

        started = begin_attempt(client, player.headers, pid)
        attempt = started.json()["attempts"][0]
        clock.now = WEDNESDAY + timedelta(minutes=3)
        submitted = record(client, player.headers, attempt["id"], 42).json()["attempts"][0]

        assert started.status_code == 201
        assert attempt["status"] == "in_progress"
        assert attempt["started_at"] == "2026-12-02T11:00:00Z"
        assert submitted["status"] == "submitted"
        assert submitted["result_value"] == 42
        assert submitted["submitted_at"] == "2026-12-02T11:03:00Z"

    def test_the_client_cannot_send_its_own_times(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        pid = _participation(client, db_session, player)
        attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

        response = client.post(
            f"/attempts/{attempt_id}/result",
            json={"value": 10, "submitted_at": "2020-01-01T00:00:00Z"},
            headers=player.headers,
        )

        assert response.status_code == 422

    def test_one_attempt_in_progress_at_a_time(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        pid = _participation(client, db_session, player)
        first = begin_attempt(client, player.headers, pid).json()

        second = begin_attempt(client, player.headers, pid)

        assert second.status_code == 409
        assert second.json()["code"] == "attempt_in_progress"
        assert second.json()["details"]["attempt_id"] == first["attempt_in_progress_id"]

    @pytest.mark.parametrize("last", [7, None], ids=["submitted", "abandoned"])
    def test_the_participation_completes_when_the_last_attempt_closes(
        self, client: TestClient, db_session: Session, player: Player, last: int | None
    ) -> None:
        pid = _participation(client, db_session, player, max_attempts=2)

        middle = play_attempt(client, player.headers, pid, 5)
        final = play_attempt(client, player.headers, pid, last)

        assert middle["state"] == "active"
        assert middle["completed_at"] is None
        assert final["state"] == "completed"
        assert final["completed_at"] is not None
        assert final["attempt_in_progress_id"] is None

    def test_a_completed_free_participation_lets_a_new_one_start(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        challenge = add_challenge(db_session, max_attempts=1)
        pid = start(client, player.headers, challenge.id, "free").json()["id"]
        play_attempt(client, player.headers, pid, 3)

        again = start(client, player.headers, challenge.id, "free")

        assert again.status_code == 201


class TestLeagueWeekEnd:
    def test_an_attempt_in_progress_at_week_end_is_abandoned_and_takes_no_result(
        self, client: TestClient, db_session: Session, player: Player, clock: Clock
    ) -> None:
        pid = _participation(client, db_session, player, mode="league")
        attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

        clock.now = NEXT_MONDAY_UTC
        read = client.get(f"/participations/{pid}", headers=player.headers).json()
        late = record(client, player.headers, attempt_id, 99)

        assert read["state"] == "expired"
        assert read["attempts"][0]["status"] == "abandoned"
        assert read["attempt_in_progress_id"] is None
        assert late.status_code == 409
        assert late.json()["code"] == "participation_closed"
        stored = db_session.scalars(select(Attempt).where(Attempt.id == attempt_id)).one()
        db_session.refresh(stored)
        assert stored.status == "abandoned"
        assert stored.result_value is None
        assert stored.abandoned_at == NEXT_MONDAY_UTC

    def test_no_new_attempts_after_the_week_ends(
        self, client: TestClient, db_session: Session, player: Player, clock: Clock
    ) -> None:
        pid = _participation(client, db_session, player, mode="league")

        clock.now = NEXT_MONDAY_UTC
        response = begin_attempt(client, player.headers, pid)

        assert response.status_code == 409
        assert response.json()["code"] == "participation_closed"
        assert response.json()["details"]["state"] == "expired"

    def test_abandoning_during_the_week_uses_the_current_time(
        self, client: TestClient, db_session: Session, player: Player, clock: Clock
    ) -> None:
        pid = _participation(client, db_session, player, mode="league", max_attempts=1)
        attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]
        start_recording(client, player.headers, attempt_id)

        clock.now = WEDNESDAY + timedelta(minutes=1)
        final = client.post(f"/attempts/{attempt_id}/abandon", headers=player.headers).json()

        assert final["attempts"][0]["abandoned_at"] == "2026-12-02T11:01:00Z"
        assert final["state"] == "completed"


class TestIdempotency:
    def test_starting_twice_with_the_same_key_returns_the_same_attempt(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        pid = _participation(client, db_session, player)
        key = new_key()

        first = begin_attempt(client, player.headers, pid, key=key)
        retry = begin_attempt(client, player.headers, pid, key=key)

        assert (first.status_code, retry.status_code) == (201, 201)
        assert retry.json() == first.json()
        assert retry.json()["attempts_used"] == 1

    def test_the_same_key_on_another_participation_is_a_conflict(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        first, second = (
            _participation(client, db_session, player),
            _participation(client, db_session, player),
        )
        key = new_key()
        begin_attempt(client, player.headers, first, key=key)

        response = begin_attempt(client, player.headers, second, key=key)

        assert response.status_code == 409
        assert response.json()["code"] == "idempotency_key_reused"

    def test_resubmitting_the_same_value_is_harmless_but_another_value_conflicts(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        pid = _participation(client, db_session, player)
        attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

        first = record(client, player.headers, attempt_id, 20)
        same = record(client, player.headers, attempt_id, 20)
        other = record(client, player.headers, attempt_id, 25)

        assert (first.status_code, same.status_code) == (200, 200)
        assert same.json() == first.json()
        assert other.status_code == 409
        assert other.json()["code"] == "attempt_not_in_progress"

    def test_abandon_is_idempotent_but_a_submitted_attempt_cannot_be_abandoned(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        pid = _participation(client, db_session, player, max_attempts=2)
        abandoned = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]
        start_recording(client, player.headers, abandoned)
        first = client.post(f"/attempts/{abandoned}/abandon", headers=player.headers)
        again = client.post(f"/attempts/{abandoned}/abandon", headers=player.headers)
        submitted = play_attempt(client, player.headers, pid, 4)["attempts"][1]["id"]

        late = client.post(f"/attempts/{submitted}/abandon", headers=player.headers)

        assert (first.status_code, again.status_code) == (200, 200)
        assert late.status_code == 409


class TestResultBounds:
    """Cotas técnicas provisionales, no reglas de producto (Fase 3)."""

    @pytest.mark.parametrize(
        ("metric_kind", "better", "value", "ok"),
        [
            ("count", "higher", 0, True),
            ("count", "higher", 100_000, True),
            ("count", "higher", -1, False),
            ("count", "higher", 100_001, False),
            ("time", "lower", 1, True),
            ("time", "lower", 3_600_000, True),
            ("time", "lower", 0, False),
            ("time", "lower", 3_600_001, False),
        ],
    )
    def test_manual_results_must_be_within_technical_bounds(
        self,
        *,
        client: TestClient,
        db_session: Session,
        player: Player,
        metric_kind: str,
        better: str,
        value: int,
        ok: bool,
    ) -> None:
        pid = _participation(client, db_session, player, metric_kind=metric_kind, better=better)
        attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

        response = record(client, player.headers, attempt_id, value)

        assert response.status_code == (200 if ok else 422)
        if not ok:
            assert response.json()["code"] == "result_out_of_range"


class TestIsolationAndRetiredChallenges:
    def test_another_users_attempts_do_not_exist_for_me(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        make_player: Callable[[], Player],
    ) -> None:
        other = make_player()
        theirs = _participation(client, db_session, other)
        attempt_id = begin_attempt(client, other.headers, theirs).json()["attempt_in_progress_id"]

        responses = [
            begin_attempt(client, player.headers, theirs),
            record(client, player.headers, attempt_id, 1),
            client.post(f"/attempts/{attempt_id}/abandon", headers=player.headers),
        ]

        assert [r.status_code for r in responses] == [404, 404, 404]
        assert [r.json()["code"] for r in responses] == [
            "participation_not_found",
            "attempt_not_found",
            "attempt_not_found",
        ]
        mine = client.get(f"/participations/{theirs}", headers=other.headers).json()
        assert mine["attempts"][0]["status"] == "in_progress"

    def test_an_open_participation_of_an_archived_challenge_can_be_finished(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        challenge = add_challenge(db_session, max_attempts=1)
        pid = start(client, player.headers, challenge.id, "league").json()["id"]
        db_session.execute(
            update(Challenge).where(Challenge.id == challenge.id).values(status="archived")
        )

        final = play_attempt(client, player.headers, pid, 11)

        assert final["state"] == "completed"
        assert final["attempts"][0]["validation_status"] == "pending"


def test_no_endpoint_exposes_another_users_results(
    client: TestClient,
    db_session: Session,
    player: Player,
    make_player: Callable[[], Player],
) -> None:
    """Ajuste 8 de la Fase 3: barre todas las lecturas que ve un usuario."""
    other = make_player()
    challenge = add_challenge(db_session, max_attempts=1)
    theirs = start(client, other.headers, challenge.id, "league").json()["id"]
    play_attempt(client, other.headers, theirs, 98_765)

    paths = [
        "/league/week",
        "/participations",
        "/participations?state=active",
        "/participations?state=finished",
        f"/challenges/{challenge.id}/availability",
        "/challenges",
        "/challenges/highlights",
        f"/challenges/{challenge.id}",
    ]
    for path in paths:
        response = client.get(path, headers=player.headers)
        assert response.status_code == 200, path
        assert "98765" not in response.text, path
        assert theirs not in response.text, path
        assert str(other.id) not in response.text, path
