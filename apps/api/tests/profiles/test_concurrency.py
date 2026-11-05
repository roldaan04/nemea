"""Carreras reales con commits: las garantías de unicidad las da la BD, no el código.

Usa `committed_sessions` (commits de verdad y limpieza al final), no la sesión con rollback.
"""

import threading
import uuid
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session, sessionmaker

from app.core.auth import AuthenticatedUser
from app.modules.profiles import service
from app.modules.profiles.errors import UsernameTakenError
from app.modules.profiles.policy import CURRENT_TERMS_VERSION
from app.modules.profiles.schemas import ProfileCreate

CLOCK = service.Clock(now=datetime(2026, 11, 5, 10, tzinfo=UTC), today=date(2026, 11, 5))


def payload(username: str) -> ProfileCreate:
    return ProfileCreate(
        username=username,
        display_name="Corredor",
        birth_date=date(2000, 1, 1),
        terms_version=CURRENT_TERMS_VERSION,
        terms_accepted=True,
    )


def run_concurrently(
    sessions: sessionmaker[Session], users: list[uuid.UUID], username: str
) -> list[object]:
    """Lanza una creación de perfil por usuario a la vez; devuelve resultado o excepción."""
    barrier = threading.Barrier(len(users))
    results: list[object] = [None] * len(users)

    def worker(index: int, user_id: uuid.UUID) -> None:
        with sessions() as session:
            barrier.wait()
            try:
                results[index] = service.create_profile(
                    session, AuthenticatedUser(user_id, None), payload(username), CLOCK
                )
            except Exception as exc:
                results[index] = exc

    threads = [threading.Thread(target=worker, args=(i, u)) for i, u in enumerate(users)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    return results


def test_two_users_racing_for_the_same_username_one_wins(
    committed_sessions: sessionmaker[Session],
) -> None:
    results = run_concurrently(committed_sessions, [uuid.uuid4(), uuid.uuid4()], "carrera")

    winners = [r for r in results if isinstance(r, tuple)]
    losers = [r for r in results if isinstance(r, UsernameTakenError)]
    assert len(winners) == 1
    assert len(losers) == 1


def test_same_user_double_submit_creates_exactly_one_profile(
    committed_sessions: sessionmaker[Session],
) -> None:
    user_id = uuid.uuid4()

    results = run_concurrently(committed_sessions, [user_id, user_id], "doble_toque")

    created_flags = sorted(r[1] for r in results if isinstance(r, tuple))
    assert created_flags == [False, True]
