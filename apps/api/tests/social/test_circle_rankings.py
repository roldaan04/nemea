"""Rankings de amigos y de grupo: mismos puntos de Liga, puestos dentro del círculo (R19)."""

from collections.abc import Callable
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.ranking.support import validated_league_entry
from tests.social.conftest import Clock, Player
from tests.social.support import create_group, join, make_friends

JANUARY = datetime(2027, 1, 13, 11, tzinfo=UTC)


def _table(body: dict[str, object]) -> list[tuple[int, int, bool]]:
    entries = body["entries"]
    assert isinstance(entries, list)
    return [(e["rank"], e["points"], e["is_me"]) for e in entries]


def test_friends_ranking_includes_zero_point_friends_and_excludes_strangers(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea, cris, stranger = make_player(), make_player(), make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    make_friends(client, db_session, ana, cris)
    challenge = add_challenge(db_session)
    validated_league_entry(client, stranger, reviewer, challenge.id, 40)  # 120: no aparece
    validated_league_entry(client, bea, reviewer, challenge.id, 30)  # 2.º del grupo: 110
    validated_league_entry(client, ana, reviewer, challenge.id, 20)  # 3.º: 105

    body = client.get("/rankings/friends", headers=ana.headers).json()
    assert body["season"] is not None
    assert body["total_players"] == 3
    assert _table(body) == [(1, 110, False), (2, 105, True), (3, 0, False)]
    assert body["me"]["rank"] == 2

    # El de Bea solo la incluye a ella y a Ana (Cris no es amiga suya).
    assert client.get("/rankings/friends", headers=bea.headers).json()["total_players"] == 2


def test_group_ranking_by_season_and_all_time(
    client: TestClient,
    db_session: Session,
    clock: Clock,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea = make_player(), make_player()
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    december = add_challenge(db_session)
    validated_league_entry(client, ana, reviewer, december.id, 30)  # 120
    clock.now = JANUARY
    january = add_challenge(db_session)
    validated_league_entry(client, bea, reviewer, january.id, 30)  # 120

    path = f"/groups/{group['id']}/ranking"
    season = client.get(path, headers=ana.headers).json()
    assert season["season"]["id"] == "2027-01"
    assert _table(season) == [(1, 120, False), (2, 0, True)]
    december_body = client.get(path, params={"season": "2026-12"}, headers=ana.headers).json()
    assert _table(december_body) == [(1, 120, True), (2, 0, False)]
    all_time = client.get(path, params={"scope": "all_time"}, headers=ana.headers).json()
    assert all_time["season"] is None
    assert sorted(_table(all_time)) == [(1, 120, False), (1, 120, True)]  # empate: mismo puesto
