"""Endpoints de perfil: creación idempotente, lectura, edición, disponibilidad y borrado."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
import time_machine
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.supabase_admin import SupabaseAdminError
from app.modules.profiles import service
from app.modules.profiles.models import AccountDeletion, Profile
from app.modules.profiles.policy import CURRENT_TERMS_VERSION
from tests.auth_support import AuthHeaders, FakeSupabaseAdmin
from tests.storage_support import FakeSupabaseStorage

# Hoy en Madrid es 2026-11-05 a esta hora UTC.
NOW = datetime(2026, 11, 5, 10, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def frozen_time() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


@pytest.fixture
def user_id() -> uuid.UUID:
    return uuid.uuid4()


def profile_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "username": "Ana_Garcia",
        "display_name": "Ana García",
        "birth_date": "2000-05-17",
        "terms_version": CURRENT_TERMS_VERSION,
        "terms_accepted": True,
        "marketing_opt_in": False,
    }
    return payload | overrides


def create(client: TestClient, headers: dict[str, str], **overrides: Any) -> Any:
    return client.post("/me/profile", json=profile_payload(**overrides), headers=headers)


class TestCreateProfile:
    def test_creates_profile_and_never_returns_birth_date(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID
    ) -> None:
        response = create(client, auth_headers(user_id))

        body = response.json()
        assert response.status_code == 201
        assert body["id"] == str(user_id)
        assert body["username"] == "ana_garcia"  # normalizado
        assert body["display_name"] == "Ana García"
        assert body["email"] == "user@example.com"
        assert body["username_change_available_at"] is None
        assert "birth_date" not in body
        assert "2000-05-17" not in response.text

    def test_stores_server_side_consent_timestamps(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        user_id: uuid.UUID,
        db_session: Session,
    ) -> None:
        create(client, auth_headers(user_id), marketing_opt_in=True)

        profile = db_session.get(Profile, user_id)
        assert profile is not None
        assert profile.terms_version == CURRENT_TERMS_VERSION
        assert profile.terms_accepted_at == NOW
        assert profile.marketing_opt_in is True
        assert profile.marketing_opt_in_updated_at == NOW

    def test_is_idempotent_for_retries(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID
    ) -> None:
        headers = auth_headers(user_id)

        first = create(client, headers)
        retry = create(client, headers)

        assert first.status_code == 201
        assert retry.status_code == 200
        assert retry.json()["id"] == first.json()["id"]

    def test_second_profile_with_other_username_is_rejected(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        response = create(client, headers, username="otra_ana")

        assert response.status_code == 409
        assert response.json()["code"] == "profile_already_exists"

    def test_username_is_unique_case_insensitively(
        self, client: TestClient, auth_headers: AuthHeaders
    ) -> None:
        create(client, auth_headers(uuid.uuid4()), username="ana_garcia")

        response = create(client, auth_headers(uuid.uuid4()), username="ANA_GARCIA")

        assert response.status_code == 409
        assert response.json()["code"] == "username_taken"

    @pytest.mark.parametrize(
        ("overrides", "status_code", "code"),
        [
            ({"username": "ad"}, 422, "username_invalid"),
            ({"username": "ana..g"}, 422, "username_invalid"),
            ({"username": "admin_ana"}, 422, "username_reserved"),
            ({"display_name": "   "}, 422, "display_name_invalid"),
            ({"terms_accepted": False}, 422, "terms_not_accepted"),
            ({"terms_version": "2020-01-01"}, 409, "terms_outdated"),
            ({"birth_date": "2027-01-01"}, 422, "birth_date_invalid"),
        ],
    )
    def test_validation_errors_have_domain_codes(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        overrides: dict[str, Any],
        status_code: int,
        code: str,
    ) -> None:
        response = create(client, auth_headers(uuid.uuid4()), **overrides)

        assert response.status_code == status_code
        assert response.json()["code"] == code

    def test_rejects_display_names_with_reserved_terms(
        self, client: TestClient, auth_headers: AuthHeaders
    ) -> None:
        response = create(client, auth_headers(uuid.uuid4()), display_name="NEMEA Oficial")

        assert response.status_code == 422
        assert response.json()["code"] == "display_name_reserved"

    def test_rejects_users_under_minimum_age_in_the_api(
        self, client: TestClient, auth_headers: AuthHeaders
    ) -> None:
        # Cumple 14 mañana (2026-11-06): hoy aún tiene 13.
        response = create(client, auth_headers(uuid.uuid4()), birth_date="2012-11-06")

        assert response.status_code == 422
        assert response.json()["code"] == "age_requirement_not_met"
        assert response.json()["details"] == {"min_age": 14}

    def test_accepts_user_turning_minimum_age_today(
        self, client: TestClient, auth_headers: AuthHeaders
    ) -> None:
        response = create(client, auth_headers(uuid.uuid4()), birth_date="2012-11-05")

        assert response.status_code == 201

    @pytest.mark.parametrize(
        ("instant_utc", "expected_status"),
        [
            # 23:30 en Madrid del 5 de noviembre: aún tiene 13 años.
            pytest.param(datetime(2026, 11, 5, 22, 30, tzinfo=UTC), 422, id="madrid-still-day-5"),
            # 00:30 en Madrid del 6 de noviembre, aunque en UTC aún sea día 5: ya tiene 14.
            pytest.param(datetime(2026, 11, 5, 23, 30, tzinfo=UTC), 201, id="madrid-already-day-6"),
        ],
    )
    def test_minimum_age_uses_the_business_timezone_date(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        instant_utc: datetime,
        expected_status: int,
    ) -> None:
        with time_machine.travel(instant_utc, tick=False):
            response = create(client, auth_headers(uuid.uuid4()), birth_date="2012-11-06")

        assert response.status_code == expected_status

    def test_rejects_unknown_fields(self, client: TestClient, auth_headers: AuthHeaders) -> None:
        response = create(client, auth_headers(uuid.uuid4()), is_premium=True)

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"

    def test_deleted_account_cannot_recreate_its_profile(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        user_id: uuid.UUID,
        db_session: Session,
    ) -> None:
        db_session.add(AccountDeletion(user_id=user_id, deleted_at=NOW))
        db_session.commit()

        response = create(client, auth_headers(user_id))

        assert response.status_code == 410
        assert response.json()["code"] == "account_deleted"


class TestGetMe:
    def test_returns_404_until_the_profile_exists(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID
    ) -> None:
        response = client.get("/me", headers=auth_headers(user_id))

        assert response.status_code == 404
        assert response.json()["code"] == "profile_not_found"

    def test_each_user_only_sees_their_own_profile(
        self, client: TestClient, auth_headers: AuthHeaders
    ) -> None:
        user_a, user_b = uuid.uuid4(), uuid.uuid4()
        create(client, auth_headers(user_a), username="ana_a")
        create(client, auth_headers(user_b), username="bea_b")

        me_a = client.get("/me", headers=auth_headers(user_a)).json()
        me_b = client.get("/me", headers=auth_headers(user_b)).json()

        assert (me_a["id"], me_a["username"]) == (str(user_a), "ana_a")
        assert (me_b["id"], me_b["username"]) == (str(user_b), "bea_b")
        assert "birth_date" not in me_a


class TestUpdateMe:
    def test_updates_display_name_and_marketing_consent(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        user_id: uuid.UUID,
        db_session: Session,
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        with time_machine.travel(datetime(2026, 11, 20, tzinfo=UTC), tick=False):
            response = client.patch(
                "/me",
                json={"display_name": " Ana G. ", "marketing_opt_in": True},
                headers=auth_headers(user_id),
            )

        assert response.status_code == 200
        assert response.json()["display_name"] == "Ana G."
        profile = db_session.get(Profile, user_id)
        assert profile is not None
        assert profile.marketing_opt_in_updated_at == datetime(2026, 11, 20, tzinfo=UTC)

    def test_display_name_cannot_take_a_reserved_term(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        response = client.patch("/me", json={"display_name": "Soporte"}, headers=headers)

        assert response.status_code == 422
        assert response.json()["code"] == "display_name_reserved"

    def test_user_cannot_modify_another_user(
        self, client: TestClient, auth_headers: AuthHeaders
    ) -> None:
        user_a, user_b = uuid.uuid4(), uuid.uuid4()
        create(client, auth_headers(user_a), username="ana_a")
        create(client, auth_headers(user_b), username="bea_b")

        client.patch("/me", json={"display_name": "Hackeado"}, headers=auth_headers(user_a))

        assert (
            client.get("/me", headers=auth_headers(user_b)).json()["display_name"] == "Ana García"
        )

    @pytest.mark.parametrize("field", ["birth_date", "id", "terms_version", "avatar_url"])
    def test_rejects_non_editable_fields(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID, field: str
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        response = client.patch("/me", json={field: "2000-01-01"}, headers=headers)

        assert response.status_code == 422

    def test_username_can_change_once_every_30_days(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        first = client.patch("/me", json={"username": "ana_nueva"}, headers=headers)
        too_soon = client.patch("/me", json={"username": "ana_otra"}, headers=headers)
        with time_machine.travel(datetime(2026, 12, 5, 10, 0, 1, tzinfo=UTC), tick=False):
            later = client.patch(
                "/me", json={"username": "ana_otra"}, headers=auth_headers(user_id)
            )

        assert first.status_code == 200
        assert first.json()["username_change_available_at"] == "2026-12-05T10:00:00Z"
        assert too_soon.status_code == 409
        assert too_soon.json()["code"] == "username_change_too_soon"
        assert too_soon.json()["details"]["available_at"].startswith("2026-12-05")
        assert later.status_code == 200
        assert later.json()["username"] == "ana_otra"

    def test_same_username_is_not_counted_as_a_change(
        self, client: TestClient, auth_headers: AuthHeaders, user_id: uuid.UUID
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        response = client.patch("/me", json={"username": "ANA_GARCIA"}, headers=headers)

        assert response.json()["username_change_available_at"] is None

    def test_cannot_take_an_existing_username(
        self, client: TestClient, auth_headers: AuthHeaders
    ) -> None:
        user_a, user_b = uuid.uuid4(), uuid.uuid4()
        create(client, auth_headers(user_a), username="ana_a")
        create(client, auth_headers(user_b), username="bea_b")

        response = client.patch("/me", json={"username": "ana_a"}, headers=auth_headers(user_b))

        assert response.status_code == 409
        assert response.json()["code"] == "username_taken"


class TestUsernameAvailability:
    @pytest.mark.parametrize(
        ("username", "available", "reason"),
        [
            ("Libre_123", True, None),
            ("ana_garcia", False, "taken"),
            ("nemea_fan", False, "reserved"),
            ("a", False, "invalid"),
        ],
    )
    def test_reports_availability(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        username: str,
        available: bool,
        reason: str | None,
    ) -> None:
        create(client, auth_headers(uuid.uuid4()), username="ana_garcia")

        response = client.get(
            f"/usernames/{username}/availability", headers=auth_headers(uuid.uuid4())
        )

        assert response.status_code == 200
        assert response.json()["available"] is available
        assert response.json()["reason"] == reason

    def test_requires_authentication(self, client: TestClient) -> None:
        assert client.get("/usernames/ana/availability").status_code == 401


class TestDeleteMe:
    def test_deletes_profile_auth_user_and_leaves_a_tombstone(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        user_id: uuid.UUID,
        db_session: Session,
        fake_admin: FakeSupabaseAdmin,
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        response = client.delete("/me", headers=headers)

        assert response.status_code == 204
        assert fake_admin.deleted == [user_id]
        assert db_session.get(Profile, user_id) is None
        assert db_session.get(AccountDeletion, user_id) is not None
        assert client.get("/me", headers=headers).status_code == 404

    def test_is_idempotent(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        user_id: uuid.UUID,
        fake_admin: FakeSupabaseAdmin,
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)

        assert client.delete("/me", headers=headers).status_code == 204
        assert client.delete("/me", headers=headers).status_code == 204

    def test_supabase_failure_keeps_everything_intact(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        user_id: uuid.UUID,
        db_session: Session,
        fake_admin: FakeSupabaseAdmin,
    ) -> None:
        headers = auth_headers(user_id)
        create(client, headers)
        fake_admin.fail_with = SupabaseAdminError

        response = client.delete("/me", headers=headers)

        assert response.status_code == 503
        assert response.json()["code"] == "auth_admin_unavailable"
        assert db_session.get(Profile, user_id) is not None
        assert db_session.get(AccountDeletion, user_id) is None

    def test_commit_failure_after_supabase_delete_is_logged_for_cleanup(
        self,
        user_id: uuid.UUID,
        db_session: Session,
        fake_admin: FakeSupabaseAdmin,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Supabase ya borró el usuario pero la BD no confirma: no se puede deshacer en Auth, así
        que queda registrado (`account_deletion_incomplete`) para limpiarlo (ADR 0002 §5)."""

        def failing_commit() -> None:
            raise OperationalError("COMMIT", {}, Exception("connection lost"))

        monkeypatch.setattr(db_session, "commit", failing_commit)
        clock = service.Clock(now=NOW, today=NOW.date())

        with pytest.raises(OperationalError):
            service.delete_account(
                db_session, user_id, fake_admin, clock, storage=FakeSupabaseStorage()
            )

        assert fake_admin.deleted == [user_id]
        incomplete = [
            record.msg
            for record in caplog.records
            if isinstance(record.msg, dict) and record.msg["event"] == "account_deletion_incomplete"
        ]
        assert len(incomplete) == 1
        assert incomplete[0]["user_id"] == str(user_id)
        assert caplog.records[-1].levelname == "ERROR"


class TestOrphanedUsernames:
    """Regresión (2026-12-03): un usuario borrado en Supabase Auth sin pasar por `DELETE /me`
    (p. ej. desde el panel) dejaba su perfil y su username ocupado para siempre (#30)."""

    def test_username_of_a_user_deleted_outside_the_api_is_available_and_can_be_reused(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        db_session: Session,
        fake_admin: FakeSupabaseAdmin,
        fake_storage: FakeSupabaseStorage,
    ) -> None:
        ghost, newcomer = uuid.uuid4(), uuid.uuid4()
        create(client, auth_headers(ghost), username="roldaan04")
        fake_storage.put(f"{ghost}/video.mp4", 10)
        fake_admin.missing.add(ghost)
        headers = auth_headers(newcomer)

        availability = client.get("/usernames/roldaan04/availability", headers=headers).json()
        assert (availability["available"], availability["reason"]) == (True, None)
        assert db_session.get(Profile, ghost) is not None  # consultar no borra nada

        response = create(client, headers, username="roldaan04")

        assert response.status_code == 201
        assert response.json()["id"] == str(newcomer)
        assert db_session.get(Profile, ghost) is None
        assert db_session.get(AccountDeletion, ghost) is not None
        assert fake_storage.deleted_prefixes == [str(ghost)]
        assert f"{ghost}/video.mp4" not in fake_storage.objects

    def test_a_username_change_can_reuse_an_orphaned_username(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        db_session: Session,
        fake_admin: FakeSupabaseAdmin,
    ) -> None:
        ghost, user = uuid.uuid4(), uuid.uuid4()
        create(client, auth_headers(ghost), username="roldaan04")
        create(client, auth_headers(user), username="otro_nombre")
        fake_admin.missing.add(ghost)

        response = client.patch("/me", json={"username": "roldaan04"}, headers=auth_headers(user))

        assert response.status_code == 200
        assert response.json()["username"] == "roldaan04"
        assert db_session.get(Profile, ghost) is None

    def test_an_existing_owner_keeps_the_username(
        self, client: TestClient, auth_headers: AuthHeaders, db_session: Session
    ) -> None:
        owner = uuid.uuid4()
        create(client, auth_headers(owner), username="roldaan04")

        response = create(client, auth_headers(uuid.uuid4()), username="roldaan04")

        assert response.json()["code"] == "username_taken"
        assert db_session.get(Profile, owner) is not None

    def test_if_supabase_cannot_answer_the_username_stays_taken(
        self,
        client: TestClient,
        auth_headers: AuthHeaders,
        db_session: Session,
        fake_admin: FakeSupabaseAdmin,
    ) -> None:
        ghost, newcomer = uuid.uuid4(), uuid.uuid4()
        create(client, auth_headers(ghost), username="roldaan04")
        fake_admin.missing.add(ghost)
        fake_admin.lookup_fails_with = SupabaseAdminError
        headers = auth_headers(newcomer)

        availability = client.get("/usernames/roldaan04/availability", headers=headers).json()
        response = create(client, headers, username="roldaan04")

        assert availability["reason"] == "taken"
        assert response.json()["code"] == "username_taken"
        assert db_session.get(Profile, ghost) is not None
