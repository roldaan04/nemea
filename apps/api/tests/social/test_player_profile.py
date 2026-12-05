"""Perfil de jugador (ADR 0011): visibilidad «mixta».

Cualquiera ve puntos, de dónde salen y récords; lo que juega esta semana, solo su círculo.
"""

from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.support import start
from tests.ranking.support import validated_league_entry
from tests.social.conftest import Player
from tests.social.support import create_group, join, make_friends, request_friend, username


def _profile(client: TestClient, viewer: Player, target: Player) -> dict[str, Any]:
    response = client.get(f"/players/{target.id}", headers=viewer.headers)
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = response.json()
    return body


def test_stranger_sees_scores_and_records_but_not_what_is_in_play(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, stranger = make_player(), make_player()
    challenge = add_challenge(db_session, title="Sentadillas", unit_label="sentadillas")
    validated_league_entry(client, ana, reviewer, challenge.id, 40)

    body = _profile(client, stranger, ana)

    assert body["relationship"] == "none"
    assert body["user"]["user_id"] is None
    assert body["season_points"] == 120
    assert body["season_rank"] == 1
    assert body["in_play"] is None
    [score] = body["season_scores"]
    assert score["challenge"]["title"] == "Sentadillas"
    assert (score["best_result"], score["rank"], score["field_size"], score["points"]) == (
        40,
        1,
        1,
        120,
    )
    assert [r["best_value"] for r in body["records"]] == [40]


def test_friends_and_group_mates_see_what_is_in_play(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, friend, mate, requester = make_player(), make_player(), make_player(), make_player()
    make_friends(client, db_session, ana, friend)
    group = create_group(client, ana)
    join(client, mate, group["invite_code"])
    request_friend(client, db_session, requester, ana)  # ana NO ha aceptado
    scored = add_challenge(db_session)
    validated_league_entry(client, ana, reviewer, scored.id, 25)
    playing = add_challenge(db_session, max_attempts=3)
    assert start(client, ana.headers, playing.id, "league").status_code == 201

    by_friend = _profile(client, friend, ana)
    by_mate = _profile(client, mate, ana)
    assert by_friend["relationship"] == "friend"
    assert by_mate["relationship"] == "group_mate"
    assert by_friend["user"]["user_id"] == str(ana.id)
    in_play = {item["challenge"]["id"]: item for item in by_friend["in_play"]}
    assert in_play[str(playing.id)]["attempts_used"] == 0
    assert in_play[str(playing.id)]["max_attempts"] == 3
    assert in_play[str(scored.id)]["best_result"] == 25
    assert in_play[str(scored.id)]["league_rank"] == 1
    assert by_mate["in_play"] == by_friend["in_play"]

    # Pedir amistad no da acceso a lo que juega: quien recibe la solicitud es Ana, no el otro.
    by_requester = _profile(client, requester, ana)
    assert by_requester["relationship"] == "none"
    assert by_requester["in_play"] is None
    # Ana sí ve a quien le pide amistad, y a sí misma con todo.
    assert _profile(client, ana, requester)["relationship"] == "incoming_request"
    me = _profile(client, ana, ana)
    assert me["relationship"] == "me"
    assert me["in_play"] is not None


def test_by_username_and_blocks(
    client: TestClient, db_session: Session, make_player: Callable[[], Player]
) -> None:
    ana, bea = make_player(), make_player()
    name = username(db_session, ana)

    found = client.get(f"/players/by-username/{name.upper()}", headers=bea.headers)
    assert found.status_code == 200, found.json()
    assert found.json()["user"]["username"] == name
    missing = client.get("/players/by-username/nadie_existe", headers=bea.headers)
    assert missing.status_code == 404

    assert (
        client.post("/blocks", json={"user_id": str(bea.id)}, headers=ana.headers).status_code
        == 204
    )
    for viewer, target in ((bea, ana), (ana, bea)):
        hidden = client.get(f"/players/{target.id}", headers=viewer.headers)
        assert hidden.status_code == 404
        assert hidden.json()["code"] == "user_not_found"
