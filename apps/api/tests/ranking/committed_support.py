"""Escenarios de Liga con commits reales (concurrencia, cierre de temporada, borrado)."""

import uuid
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session, sessionmaker

from app.modules.participations import attempts, service
from app.modules.participations.schemas import ParticipationCreate, VideoConfirmation
from app.modules.review import service as review_service
from app.modules.review.models import StaffMember
from tests.challenges.factories import build_challenge
from tests.participations.support import WEDNESDAY, add_profile, new_key
from tests.storage_support import FakeSupabaseStorage

MADRID = ZoneInfo("Europe/Madrid")
FROZEN = datetime(2027, 1, 2, 11, tzinfo=UTC)  # diciembre de 2026 ya congelado


class NoopAdmin:
    def user_exists(self, user_id: uuid.UUID) -> bool:
        return True

    def delete_user(self, user_id: uuid.UUID) -> None:
        return None


def committed_challenge(sessions: sessionmaker[Session]) -> uuid.UUID:
    with sessions() as session:
        challenge = build_challenge(max_attempts=1)
        session.add(challenge)
        session.commit()
        return challenge.id


def committed_staff(sessions: sessionmaker[Session]) -> review_service.Reviewer:
    with sessions() as session:
        staff_id = add_profile(session)
        session.add(StaffMember(user_id=staff_id, role="validator"))
        session.commit()
        return review_service.Reviewer(staff_id, "validator")


def pending_league_attempt(
    sessions: sessionmaker[Session],
    challenge_id: uuid.UUID,
    value: int,
    *,
    coins: int | None = 10_000,
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """Jugador con un intento de Liga registrado y pendiente: (usuario, participación, intento).

    `coins=None` abre el monedero como en producción (ver `add_profile`).
    """
    storage = FakeSupabaseStorage()
    with sessions() as session:
        user_id = add_profile(session, coins=coins)
        session.commit()
        participation = service.create_participation(
            session,
            user_id,
            ParticipationCreate(challenge_id=challenge_id, mode="league"),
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
        return user_id, participation.id, attempt_id


def validate_committed(
    sessions: sessionmaker[Session], reviewer: review_service.Reviewer, attempt_id: uuid.UUID
) -> None:
    with sessions() as session:
        review_service.validate_attempt(
            session, reviewer, attempt_id, value=None, now=WEDNESDAY, business_timezone=MADRID
        )


def scored_player(sessions: sessionmaker[Session]) -> tuple[uuid.UUID, uuid.UUID]:
    user_id, participation_id, attempt_id = pending_league_attempt(
        sessions, committed_challenge(sessions), 10
    )
    validate_committed(sessions, committed_staff(sessions), attempt_id)
    return user_id, participation_id
