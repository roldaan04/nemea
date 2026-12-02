"""Carreras reales (commits de verdad): huecos de Liga, doble toque y borrado de cuenta.

Todas las escrituras de un usuario toman primero el mismo cerrojo (`app.core.locks.lock_user`):
no puede haber interbloqueos y las comprobaciones de huecos son atómicas.
"""

import threading
import time
import uuid
from collections.abc import Callable
from datetime import date
from functools import partial
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.modules.participations import service
from app.modules.participations.errors import LeagueSlotsExhaustedError
from app.modules.participations.models import Participation
from app.modules.participations.schemas import ParticipationCreate
from app.modules.profiles import service as profiles_service
from app.modules.profiles.errors import ProfileNotFoundError
from app.modules.profiles.models import Profile
from tests.challenges.factories import build_challenge
from tests.participations.support import WEDNESDAY, add_profile, new_key

MADRID = ZoneInfo("Europe/Madrid")
CLOCK = profiles_service.Clock(now=WEDNESDAY, today=date(2026, 12, 2))


def _seed(sessions: sessionmaker[Session], n_challenges: int) -> tuple[uuid.UUID, list[uuid.UUID]]:
    with sessions() as session:
        user_id = add_profile(session)
        challenges = [build_challenge() for _ in range(n_challenges)]
        session.add_all(challenges)
        session.commit()
        return user_id, [c.id for c in challenges]


def _create(
    sessions: sessionmaker[Session], user_id: uuid.UUID, challenge_id: uuid.UUID, key: str
) -> object:
    with sessions() as session:
        try:
            return service.create_participation(
                session,
                user_id,
                ParticipationCreate(challenge_id=challenge_id, mode="league"),
                key,
                now=WEDNESDAY,
                business_timezone=MADRID,
            ).id
        except Exception as exc:
            return exc


def _run_together(tasks: list[Callable[[], object]]) -> list[object]:
    barrier = threading.Barrier(len(tasks))
    results: list[object] = [None] * len(tasks)

    def worker(index: int) -> None:
        barrier.wait()
        results[index] = tasks[index]()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(len(tasks))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=15)
        assert not thread.is_alive(), "Un hilo no terminó: posible interbloqueo"
    return results


def _count(sessions: sessionmaker[Session], user_id: uuid.UUID) -> int:
    with sessions() as session:
        query = (
            select(func.count()).select_from(Participation).where(Participation.user_id == user_id)
        )
        return session.scalar(query) or 0


def test_four_simultaneous_league_choices_get_exactly_three_slots(
    committed_sessions: sessionmaker[Session],
) -> None:
    user_id, challenges = _seed(committed_sessions, 4)

    results = _run_together(
        [partial(_create, committed_sessions, user_id, c, new_key()) for c in challenges]
    )

    assert sum(isinstance(r, uuid.UUID) for r in results) == 3
    assert sum(isinstance(r, LeagueSlotsExhaustedError) for r in results) == 1
    with committed_sessions() as session:
        slots = session.scalars(select(Participation.slot).where(Participation.user_id == user_id))
        assert sorted(s for s in slots if s is not None) == [1, 2, 3]


def test_a_double_tap_with_the_same_key_creates_one_participation(
    committed_sessions: sessionmaker[Session],
) -> None:
    user_id, [challenge_id] = _seed(committed_sessions, 1)
    key = new_key()

    results = _run_together(
        [lambda: _create(committed_sessions, user_id, challenge_id, key) for _ in range(3)]
    )

    assert len(set(results)) == 1
    assert isinstance(results[0], uuid.UUID)
    assert _count(committed_sessions, user_id) == 1


class _SlowAdmin:
    """Supabase lento: mantiene el borrado de cuenta dentro de su transacción (con el cerrojo)."""

    def __init__(self) -> None:
        self.entered = threading.Event()

    def delete_user(self, user_id: uuid.UUID) -> None:
        self.entered.set()
        time.sleep(0.4)


def test_starting_a_challenge_while_the_account_is_being_deleted_waits_and_fails_cleanly(
    committed_sessions: sessionmaker[Session],
) -> None:
    user_id, [challenge_id] = _seed(committed_sessions, 1)
    admin = _SlowAdmin()
    outcome: dict[str, object] = {}

    def delete() -> object:
        with committed_sessions() as session:
            profiles_service.delete_account(session, user_id, admin, CLOCK)
        return "deleted"

    def create_during_deletion() -> object:
        admin.entered.wait(timeout=5)
        outcome["create"] = _create(committed_sessions, user_id, challenge_id, new_key())
        return outcome["create"]

    _run_together([delete, create_during_deletion])

    assert isinstance(outcome["create"], ProfileNotFoundError)
    assert _count(committed_sessions, user_id) == 0
    with committed_sessions() as session:
        assert session.get(Profile, user_id) is None


def test_deletion_and_creation_racing_never_deadlock_and_leave_nothing_behind(
    committed_sessions: sessionmaker[Session],
) -> None:
    """Sin orden forzado, en bucle: o se crea antes (y el borrado lo elimina en cascada) o falla
    por perfil inexistente. Nunca interbloqueo ni participaciones huérfanas."""
    for _ in range(5):
        user_id, challenges = _seed(committed_sessions, 2)

        def delete(user_id: uuid.UUID = user_id) -> object:
            with committed_sessions() as session:
                profiles_service.delete_account(session, user_id, _SlowAdmin(), CLOCK)
            return "deleted"

        results = _run_together(
            [
                delete,
                *(partial(_create, committed_sessions, user_id, c, new_key()) for c in challenges),
            ]
        )

        assert all(isinstance(r, uuid.UUID | ProfileNotFoundError) for r in results[1:])
        assert _count(committed_sessions, user_id) == 0
        with committed_sessions() as session:
            assert session.get(Profile, user_id) is None
