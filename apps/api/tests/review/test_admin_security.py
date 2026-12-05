"""Seguridad del panel de revisión (ADR 0012): MFA, rol, auditoría, caché y límites."""

import uuid
from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.modules.review.models import AdminAuditEntry, StaffMember
from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge
from tests.participations.conftest import Clock, Player
from tests.participations.support import last_attempt_id, play_attempt, reject, start, validate

ADMIN_GETS = ["/admin/me", "/admin/attempts", "/admin/reviews"]


def _submitted(
    client: TestClient, db_session: Session, player: Player, *, mode: str = "free", value: int = 20
) -> tuple[uuid.UUID, str]:
    challenge = add_challenge(db_session, max_attempts=3)
    pid = start(client, player.headers, challenge.id, mode).json()["id"]
    return challenge.id, last_attempt_id(play_attempt(client, player.headers, pid, value))


def _audit(db_session: Session, action: str) -> list[AdminAuditEntry]:
    return list(
        db_session.scalars(select(AdminAuditEntry).where(AdminAuditEntry.action == action)).all()
    )


class TestMfa:
    @pytest.mark.parametrize("path", ADMIN_GETS)
    def test_staff_without_second_factor_is_asked_for_it(
        self,
        client: TestClient,
        reviewer: Player,
        auth_headers: AuthHeaders,
        path: str,
    ) -> None:
        response = client.get(path, headers=auth_headers(reviewer.id, aal="aal1"))

        assert response.status_code == 403
        assert response.json()["code"] == "mfa_required"

    def test_decisions_also_need_the_second_factor(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        reviewer: Player,
        auth_headers: AuthHeaders,
    ) -> None:
        _, attempt_id = _submitted(client, db_session, player)

        response = validate(client, auth_headers(reviewer.id, aal="aal1"), attempt_id)

        assert response.json()["code"] == "mfa_required"
        assert _audit(db_session, "attempt_validated") == []

    def test_role_is_checked_before_mfa_so_outsiders_learn_nothing(
        self, client: TestClient, player: Player, auth_headers: AuthHeaders
    ) -> None:
        for aal in ("aal1", "aal2"):
            response = client.get("/admin/me", headers=auth_headers(player.id, aal=aal))
            assert response.json()["code"] == "staff_only"

    def test_local_development_can_switch_mfa_off(
        self,
        app: FastAPI,
        client: TestClient,
        reviewer: Player,
        auth_headers: AuthHeaders,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(app.state.settings, "admin_require_mfa", False)

        response = client.get("/admin/me", headers=auth_headers(reviewer.id, aal="aal1"))

        assert response.status_code == 200

    @pytest.mark.parametrize("environment", ["staging", "production"])
    def test_mfa_cannot_be_switched_off_outside_local(self, environment: str) -> None:
        with pytest.raises(ValidationError, match="ADMIN_REQUIRE_MFA"):
            Settings(
                environment=environment,  # type: ignore[arg-type]
                admin_require_mfa=False,
                database_url="postgresql+psycopg://u:p@localhost:5433/x",
                supabase_url="https://x.supabase.co",
                supabase_secret_key=SecretStr("sb_secret_x"),
                _env_file=None,
            )


class TestCors:
    @pytest.mark.parametrize("origins", ["*", "https://*.example.com", "http://evil.example.com"])
    def test_only_explicit_https_or_localhost_origins(self, origins: str) -> None:
        with pytest.raises(ValidationError, match=r"CORS|Origen"):
            Settings(
                cors_origins=origins,  # type: ignore[arg-type]
                database_url="postgresql+psycopg://u:p@localhost:5433/x",
                supabase_url="https://x.supabase.co",
                supabase_secret_key=SecretStr("sb_secret_x"),
                _env_file=None,
            )

    def test_admin_origins_are_accepted(self) -> None:
        settings = Settings(
            cors_origins="http://localhost:5173, https://admin.example.com",  # type: ignore[arg-type]
            database_url="postgresql+psycopg://u:p@localhost:5433/x",
            supabase_url="https://x.supabase.co",
            supabase_secret_key=SecretStr("sb_secret_x"),
            _env_file=None,
        )
        assert settings.cors_origins == ["http://localhost:5173", "https://admin.example.com"]


class TestResponses:
    @pytest.mark.parametrize("path", ADMIN_GETS)
    def test_admin_responses_are_never_cached(
        self, client: TestClient, reviewer: Player, path: str
    ) -> None:
        response = client.get(path, headers=reviewer.headers)

        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"

    def test_me_returns_the_staff_profile_and_role(
        self, client: TestClient, reviewer: Player
    ) -> None:
        body = client.get("/admin/me", headers=reviewer.headers).json()

        assert body["user_id"] == str(reviewer.id)
        assert body["role"] == "validator"
        assert body["username"]

    def test_decisions_are_rate_limited(self, client: TestClient, reviewer: Player) -> None:
        missing = str(uuid.uuid4())
        codes = [reject(client, reviewer.headers, missing, "motivo").status_code for _ in range(61)]

        assert codes[:60] == [404] * 60
        assert codes[60] == 429


class TestQueue:
    def test_own_attempts_are_not_listed_and_filters_apply(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        reviewer: Player,
        clock: Clock,
    ) -> None:
        _submitted(client, db_session, reviewer)  # suyo: no lo puede revisar
        league_challenge, league_attempt = _submitted(client, db_session, player, mode="league")
        _, free_attempt = _submitted(client, db_session, player)

        everything = client.get("/admin/attempts", headers=reviewer.headers).json()
        league = client.get(
            "/admin/attempts", params={"mode": "league"}, headers=reviewer.headers
        ).json()
        by_challenge = client.get(
            "/admin/attempts",
            params={"challenge_id": str(league_challenge)},
            headers=reviewer.headers,
        ).json()

        assert {i["attempt_id"] for i in everything["items"]} == {league_attempt, free_attempt}
        assert everything["total_pending"] == 2
        assert [i["attempt_id"] for i in league["items"]] == [league_attempt]
        assert [i["attempt_id"] for i in by_challenge["items"]] == [league_attempt]
        item = league["items"][0]
        assert item["validation"]
        assert item["scoring"]
        assert item["better"] == "higher"

    def test_signed_videos_are_audited(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        _, attempt_id = _submitted(client, db_session, player)

        client.get("/admin/attempts", headers=reviewer.headers)

        [entry] = _audit(db_session, "queue_viewed")
        assert entry.actor_id == reviewer.id
        assert entry.details == {"signed_video_attempt_ids": [attempt_id]}

    def test_an_empty_queue_leaves_no_trace(
        self, client: TestClient, db_session: Session, reviewer: Player
    ) -> None:
        client.get("/admin/attempts", headers=reviewer.headers)

        assert _audit(db_session, "queue_viewed") == []


class TestAudit:
    def test_decisions_are_recorded_with_declared_and_accepted_values(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        reviewer: Player,
    ) -> None:
        _, corrected = _submitted(client, db_session, player, value=20)
        _, rejected = _submitted(client, db_session, player, value=30)

        validate(client, reviewer.headers, corrected, value=18)
        validate(client, reviewer.headers, corrected, value=18)  # repetir: idempotente
        reject(client, reviewer.headers, rejected, "No se ve el conteo")

        [validated_entry] = _audit(db_session, "attempt_validated")
        assert validated_entry.actor_id == reviewer.id
        assert validated_entry.target_user_id == player.id
        assert str(validated_entry.attempt_id) == corrected
        assert validated_entry.details == {
            "declared_value": 20,
            "accepted_value": 18,
            "corrected": True,
            "mode": "free",
        }
        [rejected_entry] = _audit(db_session, "attempt_rejected")
        assert str(rejected_entry.attempt_id) == rejected
        assert "No se ve" not in str(rejected_entry.details)  # el texto vive en el intento

    def test_audit_entries_cannot_be_changed_or_deleted(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        _, attempt_id = _submitted(client, db_session, player)
        reject(client, reviewer.headers, attempt_id, "Vídeo cortado")
        [entry] = _audit(db_session, "attempt_rejected")

        for statement in (
            "UPDATE admin_audit_log SET details = '{}'::jsonb WHERE id = :id",
            "DELETE FROM admin_audit_log WHERE id = :id",
        ):
            with pytest.raises(DBAPIError, match="inmutable"), db_session.begin_nested():
                db_session.execute(text(statement), {"id": entry.id})

    def test_deleting_an_account_only_anonymises_its_entries(
        self, client: TestClient, db_session: Session, player: Player, reviewer: Player
    ) -> None:
        _, attempt_id = _submitted(client, db_session, player)
        reject(client, reviewer.headers, attempt_id, "Vídeo cortado")

        db_session.execute(
            text("UPDATE admin_audit_log SET target_user_id = NULL WHERE action = :a"),
            {"a": "attempt_rejected"},
        )
        db_session.expire_all()

        [entry] = _audit(db_session, "attempt_rejected")
        assert entry.target_user_id is None
        assert entry.actor_id == reviewer.id


class TestHistory:
    def test_validators_see_their_own_decisions_and_admins_see_everyone(
        self,
        *,
        client: TestClient,
        db_session: Session,
        player: Player,
        reviewer: Player,
        make_player: Callable[[], Player],
        auth_headers: AuthHeaders,
    ) -> None:
        other = make_player()
        db_session.add(StaffMember(user_id=other.id, role="admin"))
        db_session.flush()
        admin_headers = auth_headers(other.id, aal="aal2")
        _, mine = _submitted(client, db_session, player, value=20)
        _, theirs = _submitted(client, db_session, player, value=25)
        validate(client, reviewer.headers, mine)
        reject(client, admin_headers, theirs, "Fuera de tiempo")

        own = client.get("/admin/reviews", headers=reviewer.headers).json()["items"]
        everyone = client.get("/admin/reviews", headers=admin_headers).json()["items"]

        assert [i["attempt_id"] for i in own] == [mine]
        assert own[0]["validation_status"] == "validated"
        assert {i["attempt_id"] for i in everyone} == {mine, theirs}
        rejected = next(i for i in everyone if i["attempt_id"] == theirs)
        assert rejected["rejection_reason"] == "Fuera de tiempo"
        assert rejected["reviewer_username"]
