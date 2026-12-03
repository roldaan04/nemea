"""Cierre de temporada (R20, R22, R25): XP final por puesto y «Ganador de temporada», con commits
reales. El cierre es idempotente: repetirlo no duplica XP, logros ni celebraciones."""

import threading

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.modules.economy.models import Celebration, UserAchievement
from app.modules.ranking import service as ranking
from app.modules.ranking.models import LedgerEntry
from tests.economy.support import assert_wallet_matches_ledger
from tests.ranking.committed_support import (
    FROZEN,
    committed_challenge,
    committed_staff,
    pending_league_attempt,
    validate_committed,
)


def _season_entries(session: Session, user_id: object) -> list[tuple[str, int]]:
    return sorted(
        (reason, delta)
        for reason, delta in session.execute(
            select(LedgerEntry.reason, LedgerEntry.delta).where(
                LedgerEntry.user_id == user_id,
                LedgerEntry.reason.in_(("season_end_xp", "achievement")),
            )
        )
    )


def test_close_grants_season_xp_and_the_winner_achievement_once(
    committed_sessions: sessionmaker[Session],
) -> None:
    challenge_id = committed_challenge(committed_sessions)
    reviewer = committed_staff(committed_sessions)
    winner = pending_league_attempt(committed_sessions, challenge_id, 30, coins=None)
    runner_up = pending_league_attempt(committed_sessions, challenge_id, 20, coins=None)
    for _, _, attempt_id in (winner, runner_up):
        validate_committed(committed_sessions, reviewer, attempt_id)

    with committed_sessions() as session:
        assert ranking.close_season(session, "2026-12", now=FROZEN) == 2
        assert ranking.close_season(session, "2026-12", now=FROZEN) == 2

    with committed_sessions() as session:
        assert ("season_end_xp", 1000) in _season_entries(session, winner[0])
        assert ("achievement", 500) in _season_entries(session, winner[0])  # Ganador: 500 XP
        assert ("achievement", 100) in _season_entries(session, winner[0])  # y 100 💎
        assert ("season_end_xp", 500) in _season_entries(session, runner_up[0])
        assert session.get(UserAchievement, (winner[0], "season_winner")) is not None
        assert session.get(UserAchievement, (runner_up[0], "season_winner")) is None
        season_ends = session.scalar(
            select(func.count()).select_from(Celebration).where(Celebration.kind == "season_end")
        )
        assert season_ends == 2
        for user_id, _, _ in (winner, runner_up):
            assert_wallet_matches_ledger(session, user_id)


def test_concurrent_closes_grant_once(committed_sessions: sessionmaker[Session]) -> None:
    challenge_id = committed_challenge(committed_sessions)
    user_id, _, attempt_id = pending_league_attempt(
        committed_sessions, challenge_id, 10, coins=None
    )
    validate_committed(committed_sessions, committed_staff(committed_sessions), attempt_id)
    barrier = threading.Barrier(2)
    errors: list[BaseException] = []

    def close() -> None:
        barrier.wait()
        try:
            with committed_sessions() as session:
                ranking.close_season(session, "2026-12", now=FROZEN)
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=close) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=15)
        assert not thread.is_alive(), "Un hilo no terminó: posible interbloqueo"

    assert errors == []
    with committed_sessions() as session:
        assert _season_entries(session, user_id).count(("season_end_xp", 1000)) == 1
        assert_wallet_matches_ledger(session, user_id)
