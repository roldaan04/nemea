"""Bloqueos: sin amistad, solicitudes, invitaciones ni avisos entre los dos (ADR 0008)."""

import uuid
from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.social.conftest import Player
from tests.social.support import friend_usernames, kinds, make_friends, username


def test_block_removes_friendship_and_hides_the_blocker(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    make_friends(client, db_session, ana, bea)

    blocked = client.post("/blocks", json={"user_id": str(bea.id)}, headers=ana.headers)
    assert blocked.status_code == 204
    assert (
        client.post("/blocks", json={"user_id": str(bea.id)}, headers=ana.headers).status_code
        == 204
    )
    assert friend_usernames(client, ana) == friend_usernames(client, bea) == []
    listed = client.get("/blocks", headers=ana.headers).json()["items"]
    assert [b["user"]["user_id"] for b in listed] == [str(bea.id)]

    # Ninguno de los dos puede pedir amistad al otro; al bloqueado se le responde «no existe».
    for sender, target in ((bea, ana), (ana, bea)):
        response = client.post(
            "/friends/requests",
            json={"username": username(db_session, target)},
            headers=sender.headers,
        )
        assert (response.status_code, response.json()["code"]) == (404, "user_not_found")
    code = client.get("/me/invite-code", headers=ana.headers).json()["code"]
    via_invite = client.post("/friends/invites", json={"code": code}, headers=bea.headers)
    assert via_invite.json()["code"] == "invite_not_found"


def test_pending_request_disappears_and_no_notices_after_block(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    client.post("/blocks", json={"user_id": str(ana.id)}, headers=bea.headers)
    response = client.post(
        "/friends/requests", json={"username": username(db_session, bea)}, headers=ana.headers
    )
    assert response.status_code == 404
    assert kinds(client, bea) == []


def test_unblock_does_not_restore_friendship(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    client.post("/blocks", json={"user_id": str(bea.id)}, headers=ana.headers)

    assert client.delete(f"/blocks/{bea.id}", headers=ana.headers).status_code == 204
    assert client.get("/blocks", headers=ana.headers).json()["items"] == []
    assert friend_usernames(client, ana) == []
    make_friends(client, db_session, bea, ana)  # se puede volver a empezar


def test_cannot_block_yourself_or_a_ghost(
    client: TestClient, make_player: Callable[[], Player], clock: object
) -> None:
    ana = make_player()
    me = client.post("/blocks", json={"user_id": str(ana.id)}, headers=ana.headers)
    assert me.status_code == 422
    ghost = client.post("/blocks", json={"user_id": str(uuid.uuid4())}, headers=ana.headers)
    assert ghost.status_code == 404
