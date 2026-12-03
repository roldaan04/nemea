"""Amistad mutua con solicitud e invitación personal (Fase 7, ADR 0008)."""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.ranking.support import validated_league_entry
from tests.social.conftest import Player
from tests.social.support import friend_usernames, kinds, make_friends, request_friend, username


def test_request_then_accept_makes_mutual_friends(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()

    sent = request_friend(client, db_session, ana, bea)
    assert sent["status"] == "pending"
    requests = client.get("/friends/requests", headers=bea.headers).json()
    assert [r["user"]["user_id"] for r in requests["incoming"]] == [str(ana.id)]
    assert client.get("/friends/requests", headers=ana.headers).json()["outgoing"]
    assert kinds(client, bea) == ["friend_request"]

    accepted = client.post(f"/friends/requests/{ana.id}/accept", headers=bea.headers)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    assert friend_usernames(client, ana) == [username(db_session, bea)]
    assert friend_usernames(client, bea) == [username(db_session, ana)]
    assert kinds(client, ana) == ["friend_accepted"]


def test_crossed_requests_become_a_friendship(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    request_friend(client, db_session, ana, bea)

    assert request_friend(client, db_session, bea, ana)["status"] == "accepted"
    assert friend_usernames(client, ana) == [username(db_session, bea)]


def test_request_errors(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()

    def send(sender: Player, name: str) -> tuple[int, str]:
        response = client.post("/friends/requests", json={"username": name}, headers=sender.headers)
        return response.status_code, response.json().get("code", "")

    assert send(ana, "nadie_se_llama_asi") == (404, "user_not_found")
    assert send(ana, username(db_session, ana)) == (422, "cannot_befriend_yourself")
    make_friends(client, db_session, ana, bea)
    assert send(ana, username(db_session, bea)) == (409, "already_friends")
    # Mayúsculas y espacios no cuentan: el nombre se normaliza como al registrarse.
    assert send(bea, f"  {username(db_session, ana).upper()} ")[1] == "already_friends"


def test_repeated_request_is_idempotent(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    request_friend(client, db_session, ana, bea)
    assert request_friend(client, db_session, ana, bea)["status"] == "pending"
    assert kinds(client, bea) == ["friend_request"]  # un solo aviso


def test_decline_cancel_and_remove(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea, cris = make_player(), make_player(), make_player()
    request_friend(client, db_session, ana, bea)
    assert client.delete(f"/friends/requests/{ana.id}", headers=bea.headers).status_code == 204
    assert client.get("/friends/requests", headers=ana.headers).json()["outgoing"] == []
    assert client.delete(f"/friends/requests/{ana.id}", headers=bea.headers).status_code == 404

    request_friend(client, db_session, ana, cris)
    assert client.delete(f"/friends/requests/{cris.id}", headers=ana.headers).status_code == 204
    # Aceptar una solicitud que no existe (o que enviaste tú) no crea nada.
    assert (
        client.post(f"/friends/requests/{cris.id}/accept", headers=ana.headers).status_code == 404
    )

    make_friends(client, db_session, ana, bea)
    assert client.delete(f"/friends/{bea.id}", headers=ana.headers).status_code == 204
    assert friend_usernames(client, bea) == []
    assert client.delete(f"/friends/{bea.id}", headers=ana.headers).status_code == 204


def test_invite_code_creates_friendship_directly(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    invite = client.get("/me/invite-code", headers=ana.headers).json()
    assert invite["path"] == f"/invite/{invite['code']}"
    assert client.get("/me/invite-code", headers=ana.headers).json() == invite  # estable

    own = client.post("/friends/invites", json={"code": invite["code"]}, headers=ana.headers)
    assert own.json()["code"] == "cannot_befriend_yourself"
    code = f"{invite['code'][:4].lower()}-{invite['code'][4:].lower()}"  # dictado a mano
    redeemed = client.post("/friends/invites", json={"code": code}, headers=bea.headers)
    assert redeemed.status_code == 200, redeemed.json()
    assert redeemed.json()["status"] == "accepted"
    assert friend_usernames(client, ana) == [username(db_session, bea)]
    assert kinds(client, ana) == ["friend_accepted"]


def test_rotated_invite_stops_working(
    client: TestClient, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()
    old = client.get("/me/invite-code", headers=ana.headers).json()["code"]
    new = client.post("/me/invite-code/rotate", headers=ana.headers).json()["code"]
    assert new != old

    stale = client.post("/friends/invites", json={"code": old}, headers=bea.headers)
    assert (stale.status_code, stale.json()["code"]) == (404, "invite_not_found")
    assert (
        client.post("/friends/invites", json={"code": new}, headers=bea.headers).status_code == 200
    )


def test_friend_profile_shows_level_points_and_records_only_to_friends(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea, cris = make_player(), make_player(), make_player()
    challenge = add_challenge(db_session)
    validated_league_entry(client, bea, reviewer, challenge.id, 30)
    make_friends(client, db_session, ana, bea)

    profile = client.get(f"/friends/{bea.id}", headers=ana.headers)
    assert profile.status_code == 200, profile.json()
    body = profile.json()
    assert body["season_points"] == body["all_time_points"] == 120
    assert body["level"] >= 1
    assert [r["best_value"] for r in body["records"]] == [30]
    assert "video" not in str(body).lower()

    stranger = client.get(f"/friends/{bea.id}", headers=cris.headers)
    assert (stranger.status_code, stranger.json()["code"]) == (404, "not_friends")
    assert body["relationship"] == "friend"


def test_you_can_see_who_asked_you_but_asking_grants_nothing(
    client: TestClient, db_session: Session, make_player: Callable[[], Player]
) -> None:
    ana, bea = make_player(), make_player()
    request_friend(client, db_session, ana, bea)

    incoming = client.get(f"/friends/{ana.id}", headers=bea.headers)
    assert incoming.status_code == 200, incoming.json()
    assert incoming.json()["relationship"] == "incoming_request"
    assert incoming.json()["user"]["user_id"] == str(ana.id)
    # Quien envía la solicitud no gana acceso al perfil del otro.
    outgoing = client.get(f"/friends/{bea.id}", headers=ana.headers)
    assert (outgoing.status_code, outgoing.json()["code"]) == (404, "not_friends")

    client.delete(f"/friends/requests/{ana.id}", headers=bea.headers)  # la rechaza
    gone = client.get(f"/friends/{ana.id}", headers=bea.headers)
    assert (gone.status_code, gone.json()["code"]) == (404, "not_friends")
