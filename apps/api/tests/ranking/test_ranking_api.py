"""`/seasons/current`, `/rankings/season` y `/rankings/all-time`."""

from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.ranking.service import close_season
from tests.challenges.factories import add_challenge
from tests.ranking.conftest import Clock, Player
from tests.ranking.support import validated_league_entry


@pytest.mark.parametrize(
    ("now", "season", "status"),
    [
        (datetime(2026, 12, 15, 11, tzinfo=UTC), "2026-12", "open"),
        (datetime(2027, 1, 1, 11, tzinfo=UTC), "2026-12", "validating"),
        (datetime(2027, 1, 2, 11, tzinfo=UTC), "2027-01", "open"),
    ],
)
def test_current_season(
    *, client: TestClient, clock: Clock, player: Player, now: datetime, season: str, status: str
) -> None:
    clock.now = now

    body = client.get("/seasons/current", headers=player.headers).json()

    assert (body["id"], body["status"]) == (season, status)


def test_past_season_status_is_closed(client: TestClient, player: Player) -> None:
    body = client.get("/rankings/season?season=2026-11", headers=player.headers).json()

    assert body["season"]["status"] == "closed"
    assert body["entries"] == []
    assert body["total_players"] == 0


def test_me_is_returned_even_outside_the_top(
    *,
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    players = [make_player() for _ in range(3)]
    for value, p in zip([30, 20, 10], players, strict=True):
        validated_league_entry(client, p, reviewer, challenge.id, value)
    last = players[-1]

    body = client.get("/rankings/season?limit=2", headers=last.headers).json()

    assert [entry["points"] for entry in body["entries"]] == [120, 110]
    assert body["total_players"] == 3
    assert body["me"]["rank"] == 3
    assert body["me"]["is_me"] is True
    assert not any(entry["is_me"] for entry in body["entries"])
    assert body["ahead"]["rank"] == 2  # aunque no esté en la lista recibida
    assert body["ahead"]["points"] == 110


def test_ahead_is_the_player_just_above_and_null_for_the_leader(
    *,
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    first, second = make_player(), make_player()
    validated_league_entry(client, first, reviewer, challenge.id, 30)
    validated_league_entry(client, second, reviewer, challenge.id, 20)

    mine = client.get("/rankings/season", headers=second.headers).json()
    leader = client.get("/rankings/season", headers=first.headers).json()

    assert mine["ahead"]["is_me"] is False
    assert (mine["ahead"]["rank"], mine["ahead"]["points"]) == (1, 120)
    assert leader["ahead"] is None


def test_ranking_exposes_public_profile_and_points_only(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    validated_league_entry(client, player, reviewer, add_challenge(db_session).id, 7)

    entry = client.get("/rankings/season", headers=player.headers).json()["entries"][0]

    assert set(entry) == {
        "rank",
        "username",
        "display_name",
        "avatar_url",
        "points",
        "participations",
        "is_me",
    }


def test_closed_season_serves_the_frozen_standings(
    *,
    client: TestClient,
    db_session: Session,
    clock: Clock,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    ana, bea = make_player(), make_player()
    validated_league_entry(client, ana, reviewer, challenge.id, 10)
    validated_league_entry(client, bea, reviewer, challenge.id, 10)
    closed_at = datetime(2027, 1, 2, 11, tzinfo=UTC)
    db_session.commit()  # close_season confirma su propia transacción
    assert close_season(db_session, "2026-12", now=closed_at) == 2
    clock.now = closed_at

    body = client.get("/rankings/season?season=2026-12", headers=ana.headers).json()

    assert body["season"]["status"] == "closed"
    assert [(e["rank"], e["points"]) for e in body["entries"]] == [(1, 120), (1, 120)]


@pytest.mark.parametrize("season", ["2026-13", "diciembre", "2026-1"])
def test_rejects_malformed_season(client: TestClient, player: Player, season: str) -> None:
    response = client.get(f"/rankings/season?season={season}", headers=player.headers)

    assert response.status_code == 422


@pytest.mark.parametrize("limit", [0, 101])
def test_rejects_out_of_range_limit(client: TestClient, player: Player, limit: int) -> None:
    response = client.get(f"/rankings/all-time?limit={limit}", headers=player.headers)

    assert response.status_code == 422


@pytest.mark.parametrize("path", ["/seasons/current", "/rankings/season", "/rankings/all-time"])
def test_requires_authentication(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401
