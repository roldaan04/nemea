"""Revisión de intentos por vídeo (`/admin/*`): permisos, cola, decisiones y aislamiento."""

import uuid
from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.review.models import StaffMember
from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge
from tests.participations.conftest import Clock, Player
from tests.participations.support import (
    WEDNESDAY,
    begin_attempt,
    last_attempt_id,
    play_attempt,
    reject,
    start,
    validate,
)


def _submitted(
    client: TestClient, db_session: Session, player: Player, value: int = 20, attempts: int = 2
) -> tuple[str, str]:
    pid = start(
        client, player.headers, add_challenge(db_session, max_attempts=attempts).id, "free"
    ).json()["id"]
    played = play_attempt(client, player.headers, pid, value)
    return str(pid), last_attempt_id(played)


class TestPermissions:
    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("GET", "/admin/attempts"),
            ("POST", f"/admin/attempts/{uuid.uuid4()}/validate"),
            ("POST", f"/admin/attempts/{uuid.uuid4()}/reject"),
        ],
    )
    def test_only_staff_can_review(
        self, client: TestClient, player: Player, method: str, path: str
    ) -> None:
        response = client.request(method, path, json={"reason": "motivo"}, headers=player.headers)

        assert response.status_code == 403
        assert response.json()["code"] == "staff_only"

    def test_requires_a_session(self, client: TestClient) -> None:
        assert client.get("/admin/attempts").status_code == 401

    def test_nobody_reviews_their_own_attempts(
        self, client: TestClient, db_session: Session, reviewer: Player
    ) -> None:
        _, attempt_id = _submitted(client, db_session, reviewer)

        response = validate(client, reviewer.headers, attempt_id)

        assert response.status_code == 403
        assert response.json()["code"] == "cannot_review_own_attempt"


class TestQueue:
    def test_pending_attempts_oldest_first_with_a_signed_video_link(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        reviewer: Player,
        clock: Clock,
    ) -> None:
        _, first = _submitted(client, db_session, player, value=10)
        clock.now = WEDNESDAY + timedelta(minutes=5)
        _, second = _submitted(client, db_session, player, value=12)
        _, done = _submitted(client, db_session, player, value=14)
        validate(client, reviewer.headers, done)

        items = client.get("/admin/attempts", headers=reviewer.headers).json()["items"]

        assert [i["attempt_id"] for i in items] == [first, second]
        assert items[0]["declared_value"] == 10
        assert items[0]["username"].startswith("u")
        assert items[0]["video_url"].startswith(f"https://storage.test/download/{player.id}/")
        assert "expires=600" in items[0]["video_url"]
        assert "user_id" not in items[0]

    def test_in_progress_and_abandoned_attempts_are_not_in_the_queue(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        pid = start(client, player.headers, add_challenge(db_session).id, "free").json()["id"]
        begin_attempt(client, player.headers, pid)

        assert client.get("/admin/attempts", headers=reviewer.headers).json()["items"] == []


class TestDecisions:
    def test_validate_with_the_declared_value_by_default(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        pid, attempt_id = _submitted(client, db_session, player, value=20)

        response = validate(client, reviewer.headers, attempt_id)
        mine = client.get(f"/participations/{pid}", headers=player.headers).json()

        assert response.status_code == 200
        assert response.json()["validated_value"] == 20
        assert response.json()["participation_best_result"] == 20
        assert mine["attempts"][0]["validation_status"] == "validated"
        assert mine["best_result"] == 20

    def test_repeating_the_same_decision_is_idempotent(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        _, validated = _submitted(client, db_session, player)
        _, rejected = _submitted(client, db_session, player)

        first = validate(client, reviewer.headers, validated)
        again = validate(client, reviewer.headers, validated)
        reject(client, reviewer.headers, rejected, "No se ve el balón.")
        rejected_again = reject(client, reviewer.headers, rejected, "No se ve el balón.")

        assert again.json() == first.json()
        assert rejected_again.status_code == 200

    def test_decisions_are_final(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        _, validated = _submitted(client, db_session, player)
        _, rejected = _submitted(client, db_session, player)
        validate(client, reviewer.headers, validated)
        reject(client, reviewer.headers, rejected, "No se ve el balón.")

        responses = [
            reject(client, reviewer.headers, validated, "Cambio de opinión"),
            validate(client, reviewer.headers, rejected),
            validate(client, reviewer.headers, validated, value=1),
        ]

        assert [r.status_code for r in responses] == [409, 409, 409]
        assert {r.json()["code"] for r in responses} == {"attempt_already_reviewed"}

    def test_the_owner_sees_the_rejection_reason(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        pid, attempt_id = _submitted(client, db_session, player)

        reject(client, reviewer.headers, attempt_id, "  No se ven tus pies al lanzar.  ")
        attempt = client.get(f"/participations/{pid}", headers=player.headers).json()["attempts"][0]

        assert attempt["validation_status"] == "rejected"
        assert attempt["rejection_reason"] == "No se ven tus pies al lanzar."
        assert attempt["reviewed_at"] is not None

    @pytest.mark.parametrize("reason", ["", "no", "x" * 301])
    def test_a_rejection_needs_a_clear_reason(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        reviewer: Player,
        reason: str,
    ) -> None:
        _, attempt_id = _submitted(client, db_session, player)

        assert reject(client, reviewer.headers, attempt_id, reason).status_code == 422

    def test_a_corrected_value_must_be_within_bounds(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        _, attempt_id = _submitted(client, db_session, player)

        response = validate(client, reviewer.headers, attempt_id, value=-5)

        assert response.json()["code"] == "result_out_of_range"

    def test_an_attempt_without_a_result_cannot_be_reviewed(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        pid = start(client, player.headers, add_challenge(db_session).id, "free").json()["id"]
        in_progress = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]

        response = validate(client, reviewer.headers, in_progress)

        assert response.status_code == 409
        assert response.json()["code"] == "attempt_not_reviewable"

    def test_unknown_attempts_are_not_found(self, client: TestClient, reviewer: Player) -> None:
        assert validate(client, reviewer.headers, str(uuid.uuid4())).status_code == 404

    def test_review_after_the_league_week_ended_still_counts(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        reviewer: Player,
        clock: Clock,
    ) -> None:
        pid = start(
            client, player.headers, add_challenge(db_session, max_attempts=1).id, "league"
        ).json()["id"]
        attempt_id = last_attempt_id(play_attempt(client, player.headers, pid, 30))

        clock.now = WEDNESDAY + timedelta(days=10)
        validate(client, reviewer.headers, attempt_id)

        assert (
            client.get(f"/participations/{pid}", headers=player.headers).json()["best_result"] == 30
        )


def test_admins_can_review_too(
    *,
    client: TestClient,
    db_session: Session,
    player: Player,
    make_player: Callable[[], Player],
    auth_headers: AuthHeaders,
    clock: Clock,
) -> None:
    admin = make_player()
    db_session.add(StaffMember(user_id=admin.id, role="admin"))
    db_session.flush()
    _, attempt_id = _submitted(client, db_session, player)

    assert validate(client, auth_headers(admin.id, aal="aal2"), attempt_id).status_code == 200
