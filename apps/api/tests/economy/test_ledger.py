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


def test_a_new_week_resets_the_league_bonus(db_session: Session) -> None:
    user_id = add_profile(db_session, coins=None)
    ledger = Ledger()
    ledger.add(PendingEntry(user_id, "coins_league_bonus", 450, "b", "b1", week_start=WEEK))
    ledger.add(PendingEntry(user_id, "coins_league_bonus", -100, "e", "e1", week_start=WEEK))
    ledger.flush(db_session, now=WEDNESDAY)
    next_week = date(2026, 12, 7)
    ledger.add(PendingEntry(user_id, "coins_league_bonus", 450, "b", "b2", week_start=next_week))
    ledger.flush(db_session, now=WEDNESDAY)

    wallet = db_session.get(Wallet, user_id, populate_existing=True)
    assert wallet is not None
    assert (wallet.league_bonus_week, wallet.league_bonus_coins) == (next_week, 450)


def test_entries_for_a_user_without_wallet_fail_loudly(db_session: Session) -> None:
    user_id = add_profile(db_session)
    db_session.execute(delete(Wallet).where(Wallet.user_id == user_id))
    ledger = Ledger()
    ledger.add(PendingEntry(user_id, "xp", 10, "participation_xp", "orphan"))
    with pytest.raises(LookupError, match="Monedero inexistente"):
        ledger.flush(db_session, now=WEDNESDAY)


def test_crossing_two_levels_leaves_one_celebration_with_the_new_level(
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
    assert payloads == [{"level": 4}]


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
