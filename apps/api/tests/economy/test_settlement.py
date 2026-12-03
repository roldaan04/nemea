"""Cierre semanal (economy-v2, ADR 0009) con commits reales: el script y dos cierres a la vez."""

import threading

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.modules.economy.settlement import settle_week
from app.modules.ranking.models import LedgerEntry
from app.scripts import settle_weeks
from tests.economy.support import MADRID, WEEK_CLOSES_AT, assert_wallet_matches_ledger
from tests.participations.support import THIS_WEEK
from tests.ranking.committed_support import (
    committed_challenge,
    committed_staff,
    pending_league_attempt,
    validate_committed,
)


def _diamond_entries(session: Session) -> int:
    count = session.scalar(
        select(func.count()).select_from(LedgerEntry).where(LedgerEntry.asset == "diamonds")
    )
    return count or 0


def test_cli_settles_due_weeks_once(
    committed_sessions: sessionmaker[Session],
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", test_settings.database_url)
    challenge_id = committed_challenge(committed_sessions)
    reviewer = committed_staff(committed_sessions)
    user_id, _, attempt_id = pending_league_attempt(
        committed_sessions, challenge_id, 20, coins=None
    )
    validate_committed(committed_sessions, reviewer, attempt_id)

    output = settle_weeks.run(lambda: WEEK_CLOSES_AT, MADRID)

    assert "Semana del 30/11/2026 cerrada: 1 participación repartida." in output
    assert settle_weeks.run(lambda: WEEK_CLOSES_AT, MADRID) == "No hay semanas por cerrar."
    with committed_sessions() as session:
        assert _diamond_entries(session) == 1
        assert_wallet_matches_ledger(session, user_id)


def test_simultaneous_settlements_pay_once(committed_sessions: sessionmaker[Session]) -> None:
    challenge_id = committed_challenge(committed_sessions)
    reviewer = committed_staff(committed_sessions)
    players = [
        pending_league_attempt(committed_sessions, challenge_id, value, coins=None)
        for value in (30, 20)
    ]
    for _, _, attempt_id in players:
        validate_committed(committed_sessions, reviewer, attempt_id)
    barrier = threading.Barrier(2)
    results: list[int] = []
    errors: list[BaseException] = []

    def close() -> None:
        barrier.wait()
        try:
            with committed_sessions() as session:
                results.append(
                    settle_week(session, THIS_WEEK, now=WEEK_CLOSES_AT, business_timezone=MADRID)
                )
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=close) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
        assert not thread.is_alive(), "Un hilo no terminó: posible interbloqueo"

    assert errors == []
    assert sorted(results) == [0, 2]
    with committed_sessions() as session:
        assert _diamond_entries(session) == 2
        for user_id, _, _ in players:
            assert_wallet_matches_ledger(session, user_id)
