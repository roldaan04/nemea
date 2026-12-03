"""Libro inmutable, recálculo concurrente y cierre de temporadas, con commits reales."""

import threading
import uuid
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.modules.participations import attempts, service
from app.modules.participations.schemas import ParticipationCreate, VideoConfirmation
from app.modules.profiles import service as profiles_service
from app.modules.ranking import service as ranking
from app.modules.ranking.models import LedgerEntry, ParticipationScore, Season, SeasonStanding
from app.modules.review import service as review_service
from app.modules.review.models import StaffMember
from app.scripts import close_seasons
from tests.challenges.factories import build_challenge
from tests.participations.support import WEDNESDAY, add_profile, new_key
from tests.storage_support import FakeSupabaseStorage

MADRID = ZoneInfo("Europe/Madrid")
FROZEN = datetime(2027, 1, 2, 11, tzinfo=UTC)  # diciembre de 2026 ya congelado


class _NoopAdmin:
    def user_exists(self, user_id: uuid.UUID) -> bool:
        return True

    def delete_user(self, user_id: uuid.UUID) -> None:
        return None


def _challenge(sessions: sessionmaker[Session]) -> uuid.UUID:
    with sessions() as session:
        challenge = build_challenge(max_attempts=1)
        session.add(challenge)
        session.commit()
        return challenge.id


def _staff(sessions: sessionmaker[Session]) -> review_service.Reviewer:
    with sessions() as session:
        staff_id = add_profile(session)
        session.add(StaffMember(user_id=staff_id, role="validator"))
        session.commit()
        return review_service.Reviewer(staff_id, "validator")


def _pending_league_attempt(
    sessions: sessionmaker[Session], challenge_id: uuid.UUID, value: int
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """Jugador con un intento de Liga registrado y pendiente: (usuario, participación, intento)."""
    storage = FakeSupabaseStorage()
    with sessions() as session:
        user_id = add_profile(session)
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


def _validate(
    sessions: sessionmaker[Session], reviewer: review_service.Reviewer, attempt_id: uuid.UUID
) -> None:
    with sessions() as session:
        review_service.validate_attempt(
            session, reviewer, attempt_id, value=None, now=WEDNESDAY, business_timezone=MADRID
        )


def _scored_player(sessions: sessionmaker[Session]) -> tuple[uuid.UUID, uuid.UUID]:
    user_id, participation_id, attempt_id = _pending_league_attempt(
        sessions, _challenge(sessions), 10
    )
    _validate(sessions, _staff(sessions), attempt_id)
    return user_id, participation_id


def test_two_simultaneous_validations_in_the_same_group_score_against_each_other(
    committed_sessions: sessionmaker[Session],
) -> None:
    challenge_id = _challenge(committed_sessions)
    players = [_pending_league_attempt(committed_sessions, challenge_id, v) for v in (30, 20)]
    reviewers = [_staff(committed_sessions), _staff(committed_sessions)]
    barrier = threading.Barrier(2)
    errors: list[BaseException] = []

    def decide(index: int) -> None:
        barrier.wait()
        try:
            _validate(committed_sessions, reviewers[index], players[index][2])
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=decide, args=(i,)) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=15)
        assert not thread.is_alive(), "Un hilo no terminó: posible interbloqueo"

    assert errors == []
    with committed_sessions() as session:
        scores = {
            s.participation_id: (s.points, s.rank, s.field_size)
            for s in session.scalars(select(ParticipationScore))
        }
        assert scores == {players[0][1]: (120, 1, 2), players[1][1]: (110, 2, 2)}
        for participation_id, (points, _, _) in scores.items():
            ledger_total = session.scalar(
                select(func.sum(LedgerEntry.delta)).where(
                    LedgerEntry.participation_id == participation_id
                )
            )
            assert ledger_total == points


def test_recompute_is_idempotent(committed_sessions: sessionmaker[Session]) -> None:
    _, participation_id = _scored_player(committed_sessions)
    with committed_sessions() as session:
        week_start, challenge_id = session.execute(
            select(ParticipationScore.league_week_start, ParticipationScore.challenge_id)
        ).one()
        ranking.recompute_group(
            session, challenge_id, week_start, now=WEDNESDAY, business_timezone=MADRID
        )
        session.commit()
        entries = session.scalar(
            select(func.count())
            .select_from(LedgerEntry)
            .where(LedgerEntry.participation_id == participation_id)
        )
        assert entries == 1


def test_recompute_of_an_empty_group_writes_nothing(db_session: Session) -> None:
    ranking.recompute_group(
        db_session, uuid.uuid4(), date(2026, 11, 30), now=WEDNESDAY, business_timezone=MADRID
    )

    assert db_session.scalar(select(func.count()).select_from(Season)) == 0


class TestLedgerIsImmutable:
    @pytest.mark.parametrize(
        "statement",
        [
            "UPDATE ledger_entries SET delta = delta + 1",
            "UPDATE ledger_entries SET reason = 'manual'",
            "DELETE FROM ledger_entries",
        ],
    )
    def test_entries_cannot_be_changed_or_deleted(
        self, committed_sessions: sessionmaker[Session], statement: str
    ) -> None:
        _scored_player(committed_sessions)
        with committed_sessions() as session, pytest.raises(DBAPIError, match="inmutable"):
            session.execute(text(statement))

    def test_deleting_the_account_anonymizes_its_entries(
        self, committed_sessions: sessionmaker[Session]
    ) -> None:
        user_id, participation_id = _scored_player(committed_sessions)

        with committed_sessions() as session:
            profiles_service.delete_account(
                session,
                user_id,
                _NoopAdmin(),
                profiles_service.Clock(now=WEDNESDAY, today=date(2026, 12, 2)),
                storage=FakeSupabaseStorage(),
            )

        with committed_sessions() as session:
            entry = session.scalars(
                select(LedgerEntry).where(LedgerEntry.participation_id == participation_id)
            ).one()
            assert entry.user_id is None
            assert entry.delta == 120
            assert session.scalar(select(func.count()).select_from(ParticipationScore)) == 0


class TestCloseSeason:
    def test_closes_once_with_competition_ranks(
        self, committed_sessions: sessionmaker[Session]
    ) -> None:
        user_id, _ = _scored_player(committed_sessions)

        with committed_sessions() as session:
            assert ranking.closable_seasons(session, now=FROZEN) == ["2026-12"]
            assert ranking.close_season(session, "2026-12", now=FROZEN) == 1
            assert ranking.close_season(session, "2026-12", now=FROZEN) == 1  # idempotente
            standing = session.scalars(select(SeasonStanding)).one()
            assert (standing.user_id, standing.rank, standing.points) == (user_id, 1, 120)
            assert ranking.closable_seasons(session, now=FROZEN) == []
            assert ranking.season_closed_at(session, "2026-12") == FROZEN

    def test_cannot_close_before_freezing(self, committed_sessions: sessionmaker[Session]) -> None:
        _scored_player(committed_sessions)

        with committed_sessions() as session, pytest.raises(ranking.SeasonNotFrozenError):
            ranking.close_season(session, "2026-12", now=datetime(2027, 1, 1, 12, tzinfo=UTC))

    def test_unknown_season(self, committed_sessions: sessionmaker[Session]) -> None:
        with committed_sessions() as session, pytest.raises(LookupError):
            ranking.close_season(session, "2020-01", now=FROZEN)

    def test_cli_closes_pending_seasons(
        self,
        committed_sessions: sessionmaker[Session],
        test_settings: Settings,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setenv("DATABASE_URL", test_settings.database_url)
        assert close_seasons.run(lambda: FROZEN) == "No hay temporadas por cerrar."
        _scored_player(committed_sessions)

        output = close_seasons.run(lambda: FROZEN)

        assert output == "Temporada 2026-12 cerrada: 1 jugador clasificado."
        assert close_seasons.run(lambda: FROZEN) == "No hay temporadas por cerrar."
