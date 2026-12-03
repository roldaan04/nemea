"""Avisos competitivos al validar: «te han superado» (círculo) y «han batido tu récord» (amigos)."""

from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.economy.support import validated_entry
from tests.ranking.support import validated_league_entry
from tests.social.conftest import Player
from tests.social.support import create_group, join, make_friends


def _activity(client: TestClient, player: Player) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = client.get("/me/activity", headers=player.headers).json()["items"]
    return [i for i in items if i["kind"] in {"overtaken", "record_beaten"}]


def test_friend_overtaking_and_beating_your_record_notifies_you(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], reviewer: Player
) -> None:
    ana, bea = make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    challenge = add_challenge(db_session)
    validated_league_entry(client, bea, reviewer, challenge.id, 30)  # Bea 120
    assert _activity(client, ana) == []  # Ana tenía 0: adelantarla no es noticia

    validated_league_entry(client, ana, reviewer, challenge.id, 40)  # Ana 120, Bea 110

    notices = {i["kind"]: i for i in _activity(client, bea)}
    assert set(notices) == {"overtaken", "record_beaten"}
    assert notices["overtaken"]["payload"]["margin"] == 10
    assert notices["overtaken"]["link"] == "/ranking?tab=friends"
    assert notices["record_beaten"]["payload"] | {"challenge_id": None} == {
        "username": notices["record_beaten"]["actor"]["username"],
        "challenge_id": None,
        "challenge_title": challenge.title,
        "value": 40,
        "yours": 30,
    }
    assert _activity(client, ana) == []


def test_group_mates_get_overtakes_but_not_records(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], reviewer: Player
) -> None:
    ana, bea = make_player(), make_player()
    group = create_group(client, bea)
    join(client, ana, group["invite_code"])
    challenge = add_challenge(db_session)
    validated_league_entry(client, bea, reviewer, challenge.id, 30)
    validated_league_entry(client, ana, reviewer, challenge.id, 40)

    assert [i["kind"] for i in _activity(client, bea)] == ["overtaken"]


def test_strangers_and_blocked_users_get_nothing(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], reviewer: Player
) -> None:
    ana, bea, stranger = make_player(), make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    client.post("/blocks", json={"user_id": str(ana.id)}, headers=bea.headers)
    make_friends(client, db_session, ana, stranger)
    client.delete(f"/friends/{stranger.id}", headers=ana.headers)
    challenge = add_challenge(db_session)
    validated_league_entry(client, bea, reviewer, challenge.id, 30)
    validated_league_entry(client, stranger, reviewer, challenge.id, 20)
    validated_league_entry(client, ana, reviewer, challenge.id, 40)

    assert _activity(client, bea) == []
    assert _activity(client, stranger) == []


def test_free_results_beat_records_but_never_overtake(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], reviewer: Player
) -> None:
    ana, bea = make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    challenge = add_challenge(db_session)
    validated_league_entry(client, bea, reviewer, challenge.id, 30)

    validated_entry(client, ana, reviewer, challenge.id, 45, mode="free")

    assert [i["kind"] for i in _activity(client, bea)] == ["record_beaten"]


def test_record_notice_only_when_crossing_the_friend_record(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], reviewer: Player
) -> None:
    ana, bea = make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    challenge = add_challenge(db_session)
    validated_entry(client, bea, reviewer, challenge.id, 30, mode="free")
    validated_entry(client, ana, reviewer, challenge.id, 35, mode="free")
    validated_league_entry(client, ana, reviewer, challenge.id, 50)  # ya la superaba

    assert [i["kind"] for i in _activity(client, bea)] == ["record_beaten"]
