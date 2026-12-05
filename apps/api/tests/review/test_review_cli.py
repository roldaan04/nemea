"""Herramienta de revisión por terminal (`app.scripts.review`) con commits reales."""

import threading
import uuid
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.modules.participations import attempts, service
from app.modules.participations.models import Attempt
from app.modules.participations.schemas import ParticipationCreate, VideoConfirmation
from app.modules.review import service as review_service
from app.modules.review.models import AdminAuditEntry, StaffMember
from app.scripts import review
from tests.challenges.factories import build_challenge
from tests.participations.support import WEDNESDAY, add_profile, new_key
from tests.storage_support import FakeSupabaseStorage

MADRID = ZoneInfo("Europe/Madrid")


@pytest.fixture
def cli_db(
    committed_sessions: sessionmaker[Session],
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> sessionmaker[Session]:
    monkeypatch.setenv("DATABASE_URL", test_settings.database_url)
    monkeypatch.setattr(review, "get_settings", lambda: test_settings)
    monkeypatch.setattr(review, "HttpSupabaseStorage", lambda *args: FakeSupabaseStorage())
    return committed_sessions


def _submitted_attempt(
    sessions: sessionmaker[Session], value: int = 18
) -> tuple[uuid.UUID, uuid.UUID]:
    """Crea un jugador con un intento registrado y pendiente. Devuelve (autor, intento)."""
    storage = FakeSupabaseStorage()
    with sessions() as session:
        user_id = add_profile(session)
        challenge = build_challenge(max_attempts=1)
        session.add(challenge)
        session.commit()
        participation = service.create_participation(
            session,
            user_id,
            ParticipationCreate(challenge_id=challenge.id, mode="free"),
            new_key(),
            now=WEDNESDAY,
            business_timezone=MADRID,
        )
        started = attempts.start_attempt(
            session, user_id, participation.id, new_key(), now=WEDNESDAY
        )
        attempt_id = started.attempts[0].id
        attempts.start_recording(session, user_id, attempt_id, now=WEDNESDAY)
        storage.put(f"{user_id}/{attempt_id}.mp4", 1024)
        attempts.submit_result(
            session,
            user_id,
            attempt_id,
            value,
            VideoConfirmation(content_type="video/mp4", duration_ms=20_000),
            now=WEDNESDAY,
            storage=storage,
            max_bytes=50 * 1024 * 1024,
        )
        return user_id, attempt_id


def _staff(sessions: sessionmaker[Session]) -> uuid.UUID:
    with sessions() as session:
        staff_id = add_profile(session)
        session.commit()
    assert "concedido" in review.run(["grant", str(staff_id), "validator"])
    return staff_id


def test_grant_and_revoke(cli_db: sessionmaker[Session]) -> None:
    staff_id = _staff(cli_db)
    with cli_db() as session:
        assert session.get(StaffMember, staff_id) is not None

    review.run(["revoke", str(staff_id)])

    with cli_db() as session:
        assert session.get(StaffMember, staff_id) is None
        trail = session.scalars(
            select(AdminAuditEntry.action)
            .where(AdminAuditEntry.target_user_id == staff_id)
            .order_by(AdminAuditEntry.created_at)
        ).all()
        assert trail == ["staff_granted", "staff_revoked"]  # ADR 0012: cambios de rol auditados


def test_grant_requires_a_profile(cli_db: sessionmaker[Session]) -> None:
    assert review.run(["grant", str(uuid.uuid4()), "admin"]).startswith("Error")


def test_pending_validate_and_reject_from_the_terminal(cli_db: sessionmaker[Session]) -> None:
    staff_id = _staff(cli_db)
    _, to_validate = _submitted_attempt(cli_db, value=18)
    _, to_reject = _submitted_attempt(cli_db, value=99)

    listing = review.run(["pending"])
    validated = review.run(
        ["validate", str(to_validate), "--reviewer", str(staff_id), "--value", "17"]
    )
    rejected = review.run(
        ["reject", str(to_reject), "--reviewer", str(staff_id), "--reason", "No se ve el reto."]
    )

    assert str(to_validate) in listing
    assert "https://storage.test/download/" in listing
    assert "Validado con 17" in validated
    assert "Rechazado: No se ve el reto." in rejected
    assert review.run(["pending"]) == "No hay intentos pendientes."


def test_only_staff_can_decide_from_the_terminal(cli_db: sessionmaker[Session]) -> None:
    _, attempt_id = _submitted_attempt(cli_db)

    output = review.run(["validate", str(attempt_id), "--reviewer", str(uuid.uuid4())])

    assert "staff_only" in output


def test_two_reviewers_validating_at_once_leave_one_consistent_decision(
    cli_db: sessionmaker[Session],
) -> None:
    owner, attempt_id = _submitted_attempt(cli_db, value=12)
    reviewers = [_staff(cli_db), _staff(cli_db)]
    results: list[object] = [None, None]
    barrier = threading.Barrier(2)

    def decide(index: int) -> None:
        with cli_db() as session:
            reviewer = review_service.require_staff(session, reviewers[index])
            barrier.wait()
            try:
                if index == 0:
                    results[index] = review_service.validate_attempt(
                        session,
                        reviewer,
                        attempt_id,
                        value=None,
                        now=WEDNESDAY,
                        business_timezone=MADRID,
                    )
                else:
                    results[index] = review_service.reject_attempt(
                        session, reviewer, attempt_id, reason="Duplicado", now=WEDNESDAY
                    )
            except Exception as exc:
                results[index] = exc

    threads = [threading.Thread(target=decide, args=(i,)) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=15)

    with cli_db() as session:
        attempt = session.scalars(select(Attempt).where(Attempt.id == attempt_id)).one()
        assert attempt.validation_status in {"validated", "rejected"}
        assert sum(isinstance(r, Exception) for r in results) == 1
        assert owner != attempt.reviewed_by
