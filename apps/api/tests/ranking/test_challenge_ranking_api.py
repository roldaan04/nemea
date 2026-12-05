"""Ranking de un reto en una semana de Liga (ADR 0011): el grupo que reparte los puntos (R21)."""

from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.conftest import Clock, Player
from tests.participations.support import NEXT_MONDAY_UTC, THIS_WEEK
from tests.ranking.support import league_entry, validated_league_entry


def _ranking(
    client: TestClient, player: Player, challenge_id: object, **params: str
) -> dict[str, Any]:
    response = client.get(
        f"/rankings/challenges/{challenge_id}", params=params, headers=player.headers
    )
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = response.json()
    return body


def test_lists_validated_marks_with_rank_points_and_my_row(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea, cris, dani = make_player(), make_player(), make_player(), make_player()
    challenge = add_challenge(db_session, title="Flexiones 1 minuto", unit_label="flexiones")
    validated_league_entry(client, ana, reviewer, challenge.id, 30)
    validated_league_entry(client, bea, reviewer, challenge.id, 30)  # empate con Ana
    validated_league_entry(client, cris, reviewer, challenge.id, 20)
    league_entry(client, dani, challenge.id, 99)  # sin validar: no aparece

    body = _ranking(client, cris, challenge.id)

    assert body["challenge"]["title"] == "Flexiones 1 minuto"
    assert body["challenge"]["unit_label"] == "flexiones"
    assert body["week_start"] == THIS_WEEK.isoformat()
    assert body["is_current_week"] is True
    assert body["next_week"] is None
    assert body["total_players"] == 3
    table = [(e["rank"], e["best_result"], e["points"], e["is_me"]) for e in body["entries"]]
    assert table == [(1, 30, 120, False), (1, 30, 120, False), (3, 20, 105, True)]
    assert body["me"]["rank"] == 3
    assert body["me"]["best_result"] == 20


def test_previous_weeks_and_week_validation(
    client: TestClient,
    db_session: Session,
    clock: Clock,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana = make_player()
    challenge = add_challenge(db_session)
    validated_league_entry(client, ana, reviewer, challenge.id, 12)
    clock.now = NEXT_MONDAY_UTC  # semana siguiente: la actual está vacía

    current = _ranking(client, ana, challenge.id)
    assert current["entries"] == []
    assert current["me"] is None
    assert current["previous_week"] == THIS_WEEK.isoformat()

    past = _ranking(client, ana, challenge.id, week=THIS_WEEK.isoformat())
    assert past["is_current_week"] is False
    assert past["next_week"] == current["week_start"]
    assert [e["best_result"] for e in past["entries"]] == [12]

    path = f"/rankings/challenges/{challenge.id}"
    not_monday = client.get(path, params={"week": "2026-12-01"}, headers=ana.headers)
    assert not_monday.status_code == 422
    assert not_monday.json()["code"] == "invalid_league_week"
    future = client.get(path, params={"week": "2027-01-04"}, headers=ana.headers)
    assert future.json()["code"] == "invalid_league_week"


def test_only_league_challenges(
    client: TestClient, db_session: Session, make_player: Callable[[], Player]
) -> None:
    ana = make_player()
    solo_free = add_challenge(db_session, league_eligible=False)

    response = client.get(f"/rankings/challenges/{solo_free.id}", headers=ana.headers)

    assert response.status_code == 404
    assert response.json()["code"] == "challenge_not_found"


def _leaders(client: TestClient, player: Player, **params: str) -> dict[str, Any]:
    response = client.get("/rankings/challenges/leaders", params=params, headers=player.headers)
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = response.json()
    return body


def test_week_leaders_per_league_challenge_with_ties_and_my_row(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea, cris = make_player(), make_player(), make_player()
    pullups = add_challenge(db_session, title="Dominadas", sort_order=1)
    pushups = add_challenge(db_session, title="Flexiones", sort_order=2)
    empty = add_challenge(db_session, title="Sentadillas", sort_order=3)
    free_only = add_challenge(db_session, title="Malabares", league_eligible=False)
    validated_league_entry(client, ana, reviewer, pullups.id, 10)
    validated_league_entry(client, bea, reviewer, pullups.id, 10)  # empate en cabeza
    validated_league_entry(client, cris, reviewer, pullups.id, 4)
    validated_league_entry(client, ana, reviewer, pushups.id, 25)

    body = _leaders(client, cris)

    assert body["week_start"] == THIS_WEEK.isoformat()
    assert body["is_current_week"] is True
    items = {item["challenge"]["id"]: item for item in body["items"]}
    assert str(free_only.id) not in items
    ids = [item["challenge"]["id"] for item in body["items"]]
    assert ids.index(str(pullups.id)) < ids.index(str(pushups.id)) < ids.index(str(empty.id))

    top = items[str(pullups.id)]
    assert [(e["rank"], e["best_result"], e["points"]) for e in top["leaders"]] == [
        (1, 10, 120),
        (1, 10, 120),
    ]
    assert top["total_players"] == 3
    assert (top["me"]["rank"], top["me"]["best_result"], top["me"]["is_me"]) == (3, 4, True)

    assert items[str(pushups.id)]["me"] is None
    assert items[str(empty.id)] == {
        "challenge": items[str(empty.id)]["challenge"],
        "leaders": [],
        "total_players": 0,
        "me": None,
    }


def test_week_leaders_past_week_and_validation(
    client: TestClient,
    db_session: Session,
    clock: Clock,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana = make_player()
    challenge = add_challenge(db_session)
    validated_league_entry(client, ana, reviewer, challenge.id, 12)
    clock.now = NEXT_MONDAY_UTC

    current = {i["challenge"]["id"]: i for i in _leaders(client, ana)["items"]}
    past = _leaders(client, ana, week=THIS_WEEK.isoformat())

    assert current[str(challenge.id)]["leaders"] == []
    assert past["is_current_week"] is False
    by_id = {i["challenge"]["id"]: i for i in past["items"]}
    assert [e["best_result"] for e in by_id[str(challenge.id)]["leaders"]] == [12]
    bad = client.get(
        "/rankings/challenges/leaders", params={"week": "2026-12-01"}, headers=ana.headers
    )
    assert bad.json()["code"] == "invalid_league_week"
