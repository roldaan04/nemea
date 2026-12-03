"""Grupos privados: crear, entrar por código, límites, dueño y traspaso (ADR 0008, R28)."""

from collections.abc import Callable
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import app.modules.social.groups as groups_module
from app.modules.social.models import Group
from app.modules.social.policy import CURRENT_SOCIAL
from tests.social.conftest import Player
from tests.social.support import create_group, join, kinds


def test_create_and_join_by_code(
    client: TestClient, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    group = create_group(client, ana, "  Los   del parque ")
    assert group["name"] == "Los del parque"
    assert group["is_owner"] is True
    assert group["invite_path"] == f"/join/{group['invite_code']}"

    preview = client.get(f"/groups/invites/{group['invite_code'].lower()}", headers=bea.headers)
    assert preview.status_code == 200
    assert preview.json()["is_member"] is False
    assert preview.json()["member_count"] == 1

    joined = join(client, bea, group["invite_code"])
    assert [m["user"]["user_id"] for m in joined["members"]] == [str(ana.id), str(bea.id)]
    assert join(client, bea, group["invite_code"])["member_count"] == 2  # idempotente
    assert kinds(client, ana) == ["group_joined"]

    mine = client.get("/groups", headers=bea.headers).json()
    assert [(g["name"], g["member_count"], g["is_owner"]) for g in mine["items"]] == [
        ("Los del parque", 2, False)
    ]


def test_non_members_cannot_see_the_group(
    client: TestClient, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    group = create_group(client, ana)
    for path in (f"/groups/{group['id']}", f"/groups/{group['id']}/ranking"):
        response = client.get(path, headers=bea.headers)
        assert (response.status_code, response.json()["code"]) == (404, "group_not_found")
    wrong = client.post("/groups/join", json={"code": "ZZZZZZZZ"}, headers=bea.headers)
    assert (wrong.status_code, wrong.json()["code"]) == (404, "invite_not_found")


@pytest.mark.parametrize("name", ["ab", "x" * 41, "nombre\u200boculto", "   "])
def test_invalid_group_names(
    client: TestClient, make_player: Callable[[], Player], clock: object, name: str
) -> None:
    response = client.post("/groups", json={"name": name}, headers=make_player().headers)
    assert response.status_code == 422


def test_owned_group_limit(
    client: TestClient, make_player: Callable[[], Player], clock: object
) -> None:
    ana = make_player()
    for index in range(CURRENT_SOCIAL.max_owned_groups):
        create_group(client, ana, f"Grupo {index}")
    response = client.post("/groups", json={"name": "Uno más"}, headers=ana.headers)
    assert (response.status_code, response.json()["code"]) == (409, "group_limit_reached")
    assert client.get("/groups", headers=ana.headers).json()["owned_count"] == 3


def test_member_limit(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    clock: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        groups_module, "CURRENT_SOCIAL", replace(CURRENT_SOCIAL, max_group_members=2)
    )
    ana, bea, cris = make_player(), make_player(), make_player()
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    full = client.post("/groups/join", json={"code": group["invite_code"]}, headers=cris.headers)
    assert (full.status_code, full.json()["code"]) == (409, "group_full")


def test_owner_powers(client: TestClient, make_player: Callable[[], Player], clock: object) -> None:
    ana, bea, cris = make_player(), make_player(), make_player()
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    join(client, cris, group["invite_code"])
    gid = group["id"]

    assert (
        client.patch(f"/groups/{gid}", json={"name": "Nuevo"}, headers=bea.headers).status_code
        == 403
    )
    assert client.delete(f"/groups/{gid}/members/{cris.id}", headers=bea.headers).status_code == 403
    owner_kick = client.delete(f"/groups/{gid}/members/{ana.id}", headers=ana.headers)
    assert owner_kick.json()["code"] == "cannot_remove_owner"

    renamed = client.patch(f"/groups/{gid}", json={"name": "Nuevo"}, headers=ana.headers)
    assert renamed.json()["name"] == "Nuevo"
    assert client.delete(f"/groups/{gid}/members/{cris.id}", headers=ana.headers).status_code == 204
    assert client.get(f"/groups/{gid}", headers=cris.headers).status_code == 404

    old_code = group["invite_code"]
    new_code = client.post(f"/groups/{gid}/invite-code/rotate", headers=ana.headers).json()[
        "invite_code"
    ]
    assert new_code != old_code
    stale = client.post("/groups/join", json={"code": old_code}, headers=cris.headers)
    assert stale.status_code == 404

    assert client.delete(f"/groups/{gid}", headers=bea.headers).status_code == 403
    assert client.delete(f"/groups/{gid}", headers=ana.headers).status_code == 204
    assert client.get("/groups", headers=bea.headers).json()["items"] == []


def test_owner_leaving_hands_over_to_the_oldest_member(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea, cris = make_player(), make_player(), make_player()
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    clock.now = clock.now.replace(hour=clock.now.hour + 1)  # type: ignore[attr-defined]
    join(client, cris, group["invite_code"])

    assert client.post(f"/groups/{group['id']}/leave", headers=ana.headers).status_code == 204
    detail = client.get(f"/groups/{group['id']}", headers=bea.headers).json()
    assert detail["is_owner"] is True
    assert [m["is_owner"] for m in detail["members"]] == [True, False]

    client.post(f"/groups/{group['id']}/leave", headers=bea.headers)
    client.post(f"/groups/{group['id']}/leave", headers=cris.headers)
    db_session.expire_all()
    assert db_session.get(Group, group["id"]) is None  # sin miembros, se borra


def test_deleting_the_owner_account_hands_groups_over(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea, cris = make_player(), make_player(), make_player()
    shared = create_group(client, ana, "Compartido")
    lonely = create_group(client, ana, "Solo yo")
    join(client, bea, shared["invite_code"])
    join(client, cris, shared["invite_code"])

    assert client.delete("/me", headers=ana.headers).status_code == 204
    db_session.expire_all()
    assert db_session.get(Group, lonely["id"]) is None
    detail = client.get(f"/groups/{shared['id']}", headers=bea.headers).json()
    assert detail["member_count"] == 2
    assert detail["members"][0]["is_owner"] is True
