"""Regla R19 (Fase 7): los rankings de amigos y de grupo usan los MISMOS puntos de Liga que el
ranking mensual e histórico; solo cambia quién aparece y el puesto relativo."""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.ranking.support import validated_league_entry
from tests.rules.conftest import Player
from tests.social.support import create_group, join, make_friends


def _points(body: dict[str, object]) -> dict[bool, int]:
    entries = body["entries"]
    assert isinstance(entries, list)
    return {entry["is_me"]: entry["points"] for entry in entries}


def test_friends_and_group_rankings_reuse_league_points(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea, rival = make_player(), make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    challenge = add_challenge(db_session)
    validated_league_entry(
        client, rival, reviewer, challenge.id, 50
    )  # global 1.º, fuera del círculo
    validated_league_entry(client, ana, reviewer, challenge.id, 40)
    validated_league_entry(client, bea, reviewer, challenge.id, 30)

    global_me = client.get("/rankings/season", headers=ana.headers).json()["me"]
    friends = client.get("/rankings/friends", headers=ana.headers).json()
    in_group = client.get(f"/groups/{group['id']}/ranking", headers=ana.headers).json()

    assert global_me["rank"] == 2
    for circle in (friends, in_group):
        assert circle["me"]["points"] == global_me["points"]  # mismos puntos
        assert circle["me"]["rank"] == 1  # puesto dentro del círculo
        assert circle["total_players"] == 2
    all_time = client.get("/rankings/friends", params={"scope": "all_time"}, headers=ana.headers)
    assert _points(all_time.json())[True] == global_me["points"]
