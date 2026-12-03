"""Carreras reales con commits: las garantías de unicidad las da la BD, no el código.

Usa `committed_sessions` (commits de verdad y limpieza al final), no la sesión con rollback.
"""

import threading
import time
import uuid
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session, sessionmaker

from app.core.auth import AuthenticatedUser
from app.modules.profiles import service
from app.modules.profiles.errors import AccountDeletedError, UsernameTakenError
from app.modules.profiles.models import AccountDeletion, Profile
from app.modules.profiles.policy import CURRENT_TERMS_VERSION
from app.modules.profiles.schemas import ProfileCreate
from tests.auth_support import FakeSupabaseAdmin
from tests.storage_support import FakeSupabaseStorage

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
                    session,
                    AuthenticatedUser(user_id, None),
                    payload(username),
                    CLOCK,
                    admin=FakeSupabaseAdmin(),
                    storage=FakeSupabaseStorage(),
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


class SlowSupabaseAdmin:
    """Avisa al entrar en Supabase y tarda: abre la ventana en la que se colaba la creación."""

    def __init__(self) -> None:
        self.entered = threading.Event()

    def user_exists(self, user_id: uuid.UUID) -> bool:
        return True

    def delete_user(self, user_id: uuid.UUID) -> None:
        self.entered.set()
        time.sleep(0.5)


def test_profile_cannot_be_created_while_the_account_is_being_deleted(
    committed_sessions: sessionmaker[Session],
) -> None:
    """Regresión (auditoría I1): borrar la cuenta y crear el perfil a la vez dejaba un perfil
    (con fecha de nacimiento) de una cuenta ya borrada en Supabase."""
    user_id = uuid.uuid4()
    admin = SlowSupabaseAdmin()
    outcome: dict[str, object] = {}

    def delete() -> None:
        with committed_sessions() as session:
            service.delete_account(session, user_id, admin, CLOCK, storage=FakeSupabaseStorage())

    def create() -> None:
        admin.entered.wait(timeout=5)
        with committed_sessions() as session:
            try:
                outcome["create"] = service.create_profile(
                    session,
                    AuthenticatedUser(user_id, None),
                    payload("carrera_borrado"),
                    CLOCK,
                    admin=FakeSupabaseAdmin(),
                    storage=FakeSupabaseStorage(),
                )
            except Exception as exc:
                outcome["create"] = exc

    threads = [threading.Thread(target=delete), threading.Thread(target=create)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    with committed_sessions() as session:
        assert session.get(AccountDeletion, user_id) is not None
        assert session.get(Profile, user_id) is None
    assert isinstance(outcome["create"], AccountDeletedError)
