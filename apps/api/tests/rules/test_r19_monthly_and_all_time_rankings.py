"""Regla R19: hay ranking mensual (por temporada) e histórico (suma de todas).

Ambos se ordenan por puntos de Liga con ranking de competición. Amigos llega en la Fase 7.
"""

from collections.abc import Callable
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.ranking.support import validated_league_entry
from tests.rules.conftest import Clock, Player

DECEMBER = datetime(2026, 12, 9, 11, tzinfo=UTC)
JANUARY = datetime(2027, 1, 13, 11, tzinfo=UTC)


def _points(body: dict[str, object]) -> list[tuple[int, int]]:
    entries = body["entries"]
    assert isinstance(entries, list)
    return [(entry["rank"], entry["points"]) for entry in entries]


def test_monthly_ranking_counts_one_season_and_all_time_adds_them_all(
    *,
    client: TestClient,
    db_session: Session,
    clock: Clock,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea = make_player(), make_player()
    clock.now = DECEMBER
    december_challenge = add_challenge(db_session)
    validated_league_entry(client, ana, reviewer, december_challenge.id, 30)  # 120
    validated_league_entry(client, bea, reviewer, december_challenge.id, 20)  # 110
    clock.now = JANUARY
    january_challenge = add_challenge(db_session)
    validated_league_entry(client, bea, reviewer, january_challenge.id, 50)  # 120

    december = client.get("/rankings/season?season=2026-12", headers=ana.headers).json()
    january = client.get("/rankings/season", headers=ana.headers).json()
    all_time = client.get("/rankings/all-time", headers=ana.headers).json()

    assert december["season"]["id"] == "2026-12"
    assert _points(december) == [(1, 120), (2, 110)]
    assert december["entries"][0]["is_me"] is True
    assert january["season"]["id"] == "2027-01"
    assert _points(january) == [(1, 120)]
    assert january["me"] is None
    assert all_time["season"] is None
    assert _points(all_time) == [(1, 230), (2, 120)]
    assert all_time["me"]["rank"] == 2
