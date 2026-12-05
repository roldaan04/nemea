"""Vídeo de los intentos (Fase 4): subida firmada, comprobación en Storage y borrado de cuenta."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.supabase_storage import StorageUnavailableError
from app.modules.profiles.models import Profile
from tests.challenges.factories import add_challenge
from tests.participations.conftest import Clock, Player
from tests.participations.support import (
    NEXT_MONDAY_UTC,
    VIDEO,
    begin_attempt,
    record,
    request_upload,
    start,
    start_recording,
)
from tests.storage_support import FakeSupabaseStorage


def _attempt(
    client: TestClient, db_session: Session, player: Player, mode: str = "free"
) -> tuple[str, str]:
    pid = start(client, player.headers, add_challenge(db_session).id, mode).json()["id"]
    attempt_id = begin_attempt(client, player.headers, pid).json()["attempt_in_progress_id"]
    return str(pid), str(attempt_id)


class TestSignedUpload:
    def test_returns_a_direct_put_upload_into_the_users_private_folder(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        _, attempt_id = _attempt(client, db_session, player)

        response = request_upload(client, player.headers, attempt_id, "video/quicktime")

        assert response.status_code == 200
        body = response.json()
        assert body["method"] == "PUT"
        assert body["headers"] == {"content-type": "video/quicktime", "x-upsert": "true"}
        assert body["max_bytes"] == 50 * 1024 * 1024
        assert body["expires_in_seconds"] == 7200
        assert fake_storage.signed_uploads == [f"{player.id}/{attempt_id}.mov"]
        assert body["upload_url"].startswith("https://storage.test/upload/")

    def test_only_mp4_and_mov_are_accepted(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        _, attempt_id = _attempt(client, db_session, player)

        response = request_upload(client, player.headers, attempt_id, "video/webm")

        assert response.status_code == 422

    def test_no_upload_for_a_closed_attempt_or_week(
        self, client: TestClient, db_session: Session, player: Player, clock: Clock
    ) -> None:
        _, abandoned = _attempt(client, db_session, player)
        start_recording(client, player.headers, abandoned)
        client.post(f"/attempts/{abandoned}/abandon", headers=player.headers)
        _, league_attempt = _attempt(client, db_session, player, mode="league")

        closed = request_upload(client, player.headers, abandoned)
        clock.now = NEXT_MONDAY_UTC
        expired = request_upload(client, player.headers, league_attempt)

        assert closed.json()["code"] == "attempt_not_in_progress"
        assert expired.json()["code"] == "participation_closed"

    def test_another_users_attempt_cannot_get_an_upload(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        make_player: Callable[[], Player],
    ) -> None:
        _, theirs = _attempt(client, db_session, make_player())

        response = request_upload(client, player.headers, theirs)

        assert response.status_code == 404

    def test_storage_down_is_a_503(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        _, attempt_id = _attempt(client, db_session, player)
        fake_storage.fail_with = StorageUnavailableError

        response = request_upload(client, player.headers, attempt_id)

        assert response.status_code == 503
        assert response.json()["code"] == "storage_unavailable"


class TestResultWithVideo:
    def test_records_the_verified_video_and_leaves_the_attempt_pending(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        _, attempt_id = _attempt(client, db_session, player)

        body = record(client, player.headers, attempt_id, 25).json()
        attempt = body["attempts"][0]

        assert attempt["status"] == "submitted"
        assert attempt["validation_status"] == "pending"
        assert attempt["has_video"] is True
        assert attempt["video_duration_ms"] == 30_000
        assert body["best_result"] is None

    def test_a_result_without_video_is_rejected(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        _, attempt_id = _attempt(client, db_session, player)

        response = client.post(
            f"/attempts/{attempt_id}/result", json={"value": 3}, headers=player.headers
        )

        assert response.status_code == 422

    def test_the_video_must_exist_in_storage(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        fake_storage.auto_upload = False
        pid, attempt_id = _attempt(client, db_session, player)

        response = record(client, player.headers, attempt_id, 25)

        assert response.status_code == 422
        assert response.json()["code"] == "video_missing"
        participation = client.get(f"/participations/{pid}", headers=player.headers).json()
        assert participation["attempts"][0]["status"] == "in_progress"

    def test_a_video_over_the_size_limit_is_rejected(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        fake_storage.upload_size_bytes = 50 * 1024 * 1024 + 1
        _, attempt_id = _attempt(client, db_session, player)

        response = record(client, player.headers, attempt_id, 25)

        assert response.json()["code"] == "video_too_large"

    def test_the_stored_type_must_match_the_declared_one(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        fake_storage.upload_content_type = "application/octet-stream"
        _, attempt_id = _attempt(client, db_session, player)

        response = record(client, player.headers, attempt_id, 25)

        assert response.json()["code"] == "video_type_not_allowed"

    @pytest.mark.parametrize("duration_ms", [0, 999, 630_001])
    def test_the_declared_duration_must_be_plausible(
        self, client: TestClient, db_session: Session, player: Player, duration_ms: int
    ) -> None:
        _, attempt_id = _attempt(client, db_session, player)

        response = record(
            client,
            player.headers,
            attempt_id,
            25,
            video={**VIDEO, "duration_ms": duration_ms},
        )

        assert response.json()["code"] == "video_duration_out_of_range"

    def test_a_failed_submission_leaves_the_attempt_in_progress_to_retry(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        fake_storage.auto_upload = False
        pid, attempt_id = _attempt(client, db_session, player)
        record(client, player.headers, attempt_id, 25)

        fake_storage.auto_upload = True
        retried = record(client, player.headers, attempt_id, 25)

        assert retried.status_code == 200
        participation = client.get(f"/participations/{pid}", headers=player.headers).json()
        assert participation["attempts"][0]["validation_status"] == "pending"


class TestAccountDeletion:
    def test_deleting_the_account_deletes_every_video_of_the_user(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        _, attempt_id = _attempt(client, db_session, player)
        record(client, player.headers, attempt_id, 25)
        fake_storage.put(f"{player.id}/huerfano.mp4", 10)

        response = client.delete("/me", headers=player.headers)

        assert response.status_code == 204
        assert fake_storage.deleted_prefixes == [str(player.id)]
        assert not [p for p in fake_storage.objects if p.startswith(f"{player.id}/")]

    def test_if_storage_fails_nothing_is_deleted_and_it_can_be_retried(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        # En la sesión de tests, `commit` libera el savepoint: el perfil ya existía antes de borrar.
        db_session.commit()
        fake_storage.fail_with = StorageUnavailableError

        response = client.delete("/me", headers=player.headers)

        assert response.status_code == 503
        db_session.expire_all()
        assert db_session.get(Profile, player.id) is not None
