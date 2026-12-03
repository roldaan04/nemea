"""Feed de actividad y registro de dispositivos (Fase 7)."""

from collections.abc import Callable
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.notifications.models import PushToken
from tests.social.conftest import Clock, Player
from tests.social.support import request_friend

TOKEN = "ExponentPushToken[abcdefghij0123456789]"


def test_feed_is_paginated_newest_first_and_counts_unread(
    client: TestClient, db_session: Session, clock: Clock, make_player: Callable[[], Player]
) -> None:
    ana = make_player()
    senders = [make_player() for _ in range(3)]
    for sender in senders:
        request_friend(client, db_session, sender, ana)
        clock.now += timedelta(minutes=1)

    first = client.get("/me/activity", params={"limit": 2}, headers=ana.headers).json()
    assert first["unread_count"] == 3
    assert [item["read"] for item in first["items"]] == [False, False]
    assert first["items"][0]["actor"]["username"] != first["items"][1]["actor"]["username"]
    assert first["items"][0]["link"] == "/friends?tab=requests"
    second = client.get(
        "/me/activity", params={"limit": 2, "cursor": first["next_cursor"]}, headers=ana.headers
    ).json()
    assert len(second["items"]) == 1
    assert second["next_cursor"] is None
    assert client.get("/me/activity/unread", headers=ana.headers).json() == {"unread_count": 3}

    assert client.post("/me/activity/read", headers=ana.headers).status_code == 204
    after = client.get("/me/activity", headers=ana.headers).json()
    assert after["unread_count"] == 0
    assert all(item["read"] for item in after["items"])


def test_invalid_cursor_is_rejected(
    client: TestClient, make_player: Callable[[], Player], clock: Clock
) -> None:
    response = client.get("/me/activity", params={"cursor": "nope"}, headers=make_player().headers)
    assert (response.status_code, response.json()["code"]) == (422, "invalid_cursor")


def test_push_token_registration_moves_device_between_accounts(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: Clock
) -> None:
    ana, bea = make_player(), make_player()
    body = {"token": TOKEN, "platform": "android"}
    assert client.post("/me/push-tokens", json=body, headers=ana.headers).status_code == 204
    assert client.post("/me/push-tokens", json=body, headers=ana.headers).status_code == 204
    assert client.post("/me/push-tokens", json=body, headers=bea.headers).status_code == 204
    db_session.expire_all()
    token = db_session.get(PushToken, TOKEN)
    assert token is not None
    assert token.user_id == bea.id

    # Ana ya no es dueña: su baja no borra el dispositivo de Bea.
    assert client.delete(f"/me/push-tokens/{TOKEN}", headers=ana.headers).status_code == 204
    db_session.expire_all()
    assert db_session.get(PushToken, TOKEN) is not None
    assert client.delete(f"/me/push-tokens/{TOKEN}", headers=bea.headers).status_code == 204
    db_session.expire_all()
    assert db_session.get(PushToken, TOKEN) is None


def test_push_token_format_is_validated(
    client: TestClient, make_player: Callable[[], Player], clock: Clock
) -> None:
    headers = make_player().headers
    for body in (
        {"token": "not-a-token", "platform": "android"},
        {"token": TOKEN, "platform": "web"},
    ):
        assert client.post("/me/push-tokens", json=body, headers=headers).status_code == 422
