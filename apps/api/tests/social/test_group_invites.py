"""Invitar a amigos a un grupo ya creado: aviso con «Unirme», sin spam (Fase 7, ADR 0008)."""

from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.social.conftest import Player
from tests.social.support import create_group, join, make_friends


def _invite(client: TestClient, player: Player, group_id: str, *targets: Player) -> Any:
    return client.post(
        f"/groups/{group_id}/invites",
        json={"user_ids": [str(t.id) for t in targets]},
        headers=player.headers,
    )


def _invites(client: TestClient, player: Player) -> list[dict[str, Any]]:
    items = client.get("/me/activity", headers=player.headers).json()["items"]
    return [i for i in items if i["kind"] == "group_invite"]


def test_friend_gets_a_notice_that_opens_the_join_preview(
    client: TestClient, db_session: Session, make_player: Callable[[], Player]
) -> None:
    ana, bea = make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    group = create_group(client, ana, "Keloke")

    response = _invite(client, ana, group["id"], bea)

    assert response.status_code == 200, response.json()
    assert response.json() == {"invited": [str(bea.id)]}
    [notice] = _invites(client, bea)
    assert notice["link"] == group["invite_path"]
    assert "Keloke" in notice["body"]
    # Entrar sigue siendo con el código del enlace.
    assert join(client, bea, group["invite_code"])["member_count"] == 2


def test_only_friends_who_are_not_members_and_only_once_per_code(
    client: TestClient, db_session: Session, make_player: Callable[[], Player]
) -> None:
    ana, bea, cris, dani = make_player(), make_player(), make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    make_friends(client, db_session, ana, cris)
    group = create_group(client, ana)
    join(client, cris, group["invite_code"])

    first = _invite(client, ana, group["id"], bea, cris, dani, ana).json()
    again = _invite(client, ana, group["id"], bea).json()

    assert first == {"invited": [str(bea.id)]}  # cris ya es miembro; dani no es amigo; ana eres tú
    assert again == {"invited": []}
    assert len(_invites(client, bea)) == 1
    assert _invites(client, dani) == []

    rotated = client.post(f"/groups/{group['id']}/invite-code/rotate", headers=ana.headers).json()
    assert _invite(client, ana, group["id"], bea).json() == {"invited": [str(bea.id)]}
    assert _invites(client, bea)[0]["link"] == rotated["invite_path"]


def test_any_member_can_invite_but_outsiders_cannot(
    client: TestClient, db_session: Session, make_player: Callable[[], Player]
) -> None:
    ana, bea, cris = make_player(), make_player(), make_player()
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    make_friends(client, db_session, bea, cris)
    make_friends(client, db_session, ana, cris)

    assert _invite(client, bea, group["id"], cris).json() == {"invited": [str(cris.id)]}
    outsider = _invite(client, cris, group["id"], ana)
    assert (outsider.status_code, outsider.json()["code"]) == (404, "group_not_found")


def test_blocked_friends_are_not_invited(
    client: TestClient, db_session: Session, make_player: Callable[[], Player]
) -> None:
    ana, bea = make_player(), make_player()
    make_friends(client, db_session, ana, bea)
    group = create_group(client, ana)
    client.post("/blocks", json={"user_id": str(ana.id)}, headers=bea.headers)

    assert _invite(client, ana, group["id"], bea).json() == {"invited": []}
    assert _invites(client, bea) == []


def test_invite_list_is_validated(client: TestClient, make_player: Callable[[], Player]) -> None:
    ana = make_player()
    group = create_group(client, ana)

    empty = client.post(
        f"/groups/{group['id']}/invites", json={"user_ids": []}, headers=ana.headers
    )

    assert empty.status_code == 422
