"""Libro de economía: idempotencia, proyección en el monedero y concurrencia sin interbloqueos."""

import threading
from datetime import date

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.modules.economy.ledger import Ledger, PendingEntry
from app.modules.economy.models import Celebration, Wallet
from app.modules.ranking.models import LedgerEntry
from tests.economy.support import assert_wallet_matches_ledger
from tests.participations.support import WEDNESDAY, add_profile
from tests.ranking.committed_support import (
    committed_challenge,
    committed_staff,
    pending_league_attempt,
    validate_committed,
)

WEEK = date(2026, 11, 30)


def test_a_repeated_key_applies_once(db_session: Session) -> None:
    user_id = add_profile(db_session, coins=None)
    for _ in range(2):
        ledger = Ledger()
        ledger.add(PendingEntry(user_id, "xp", 40, "participation_xp", f"k:{user_id}"))
        ledger.flush(db_session, now=WEDNESDAY)

    assert db_session.get(Wallet, user_id, populate_existing=True).xp == 40  # type: ignore[union-attr]
    assert_wallet_matches_ledger(db_session, user_id)


def test_zero_deltas_are_not_written(db_session: Session) -> None:
    user_id = add_profile(db_session, coins=None)
    ledger = Ledger()
    ledger.add(PendingEntry(user_id, "diamonds", 0, "free_diamonds", "zero"))

    assert ledger.flush(db_session, now=WEDNESDAY) == []


def test_entries_for_a_user_without_wallet_fail_loudly(db_session: Session) -> None:
    user_id = add_profile(db_session)
    db_session.execute(delete(Wallet).where(Wallet.user_id == user_id))
    ledger = Ledger()
    ledger.add(PendingEntry(user_id, "xp", 10, "participation_xp", "orphan"))
    with pytest.raises(LookupError, match="Monedero inexistente"):
        ledger.flush(db_session, now=WEDNESDAY)


def test_crossing_two_levels_leaves_one_celebration_from_the_old_level(
    db_session: Session,
) -> None:
    user_id = add_profile(db_session, coins=None)
    ledger = Ledger()
    ledger.add(PendingEntry(user_id, "xp", 650, "season_end_xp", "big"))
    ledger.flush(db_session, now=WEDNESDAY)
    db_session.flush()

    payloads = list(
        db_session.scalars(select(Celebration.payload).where(Celebration.user_id == user_id))
    )
    assert payloads == [{"from_level": 1, "level": 4, "xp_gained": 650}]


def test_an_unseen_level_up_grows_instead_of_stacking(db_session: Session) -> None:
    """Dos subidas sin ver la primera: una sola celebración «del 1 al 3» con toda la XP."""
    user_id = add_profile(db_session, coins=None)
    for key, xp in (("a", 120), ("b", 30), ("c", 200)):  # 120 → nivel 2; 350 → nivel 3
        ledger = Ledger()
        ledger.add(PendingEntry(user_id, "xp", xp, "participation_xp", f"{key}:{user_id}"))
        ledger.flush(db_session, now=WEDNESDAY)
        db_session.flush()

    payloads = list(
        db_session.scalars(select(Celebration.payload).where(Celebration.user_id == user_id))
    )
    assert payloads == [{"from_level": 1, "level": 3, "xp_gained": 350}]


def test_xp_without_level_up_and_nothing_pending_celebrates_nothing(db_session: Session) -> None:
    user_id = add_profile(db_session, coins=None)
    ledger = Ledger()
    ledger.add(PendingEntry(user_id, "xp", 50, "participation_xp", f"x:{user_id}"))
    ledger.flush(db_session, now=WEDNESDAY)
    db_session.flush()

    assert db_session.scalar(select(func.count()).select_from(Celebration)) == 0


def test_simultaneous_validations_keep_every_wallet_consistent(
    committed_sessions: sessionmaker[Session],
) -> None:
    """Cuatro revisores validan a la vez en el mismo grupo: los recálculos tocan monederos de
    varios jugadores. Ninguno se bloquea y cada saldo cuadra con su libro."""
    challenge_id = committed_challenge(committed_sessions)
    players = [
        pending_league_attempt(committed_sessions, challenge_id, value, coins=None)
        for value in (40, 30, 20, 10)
    ]
    reviewers = [committed_staff(committed_sessions) for _ in players]
    barrier = threading.Barrier(len(players))
    errors: list[BaseException] = []

    def decide(index: int) -> None:
        barrier.wait()
        try:
            validate_committed(committed_sessions, reviewers[index], players[index][2])
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=decide, args=(i,)) for i in range(len(players))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
        assert not thread.is_alive(), "Un hilo no terminó: posible interbloqueo"

    assert errors == []
    with committed_sessions() as session:
        for user_id, _, _ in players:
            assert_wallet_matches_ledger(session, user_id)
        keys = session.scalar(select(func.count(func.distinct(LedgerEntry.idempotency_key))))
        assert keys == session.scalar(select(func.count()).select_from(LedgerEntry))
