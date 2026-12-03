"""Utilidades de tests sociales: amistades y grupos vía API."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.profiles.models import Profile
from tests.participations.conftest import Player


def username(session: Session, player: Player) -> str:
    name = session.scalar(select(Profile.username).where(Profile.id == player.id))
    assert name is not None
    return name


def request_friend(
    client: TestClient, session: Session, sender: Player, target: Player
) -> dict[str, Any]:
    response = client.post(
        "/friends/requests",
        json={"username": username(session, target)},
        headers=sender.headers,
    )
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = response.json()
    return body


def make_friends(client: TestClient, session: Session, a: Player, b: Player) -> None:
    request_friend(client, session, a, b)
    response = client.post(f"/friends/requests/{a.id}/accept", headers=b.headers)
    assert response.status_code == 200, response.json()


def friend_usernames(client: TestClient, player: Player) -> list[str]:
    response = client.get("/friends", headers=player.headers)
    assert response.status_code == 200, response.json()
    return [item["user"]["username"] for item in response.json()["items"]]


def create_group(client: TestClient, owner: Player, name: str = "Los del parque") -> dict[str, Any]:
    response = client.post("/groups", json={"name": name}, headers=owner.headers)
    assert response.status_code == 201, response.json()
    body: dict[str, Any] = response.json()
    return body


def join(client: TestClient, player: Player, code: str) -> dict[str, Any]:
    response = client.post("/groups/join", json={"code": code}, headers=player.headers)
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = response.json()
    return body


def kinds(client: TestClient, player: Player) -> list[str]:
    response = client.get("/me/activity", headers=player.headers)
    assert response.status_code == 200, response.json()
    return [item["kind"] for item in response.json()["items"]]
