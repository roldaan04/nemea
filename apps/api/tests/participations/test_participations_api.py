"""API de participaciones: idempotencia, aislamiento, retos retirados, paginación y errores."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from tests.challenges.factories import add_challenge, draft_fields
from tests.participations.conftest import Clock, Player
from tests.participations.support import NEXT_MONDAY_UTC, new_key, start


class TestIdempotency:
    def test_same_key_and_content_returns_the_original_participation(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        challenge = add_challenge(db_session)
        key = new_key()

        first = start(client, player.headers, challenge.id, "league", key=key)
        retry = start(client, player.headers, challenge.id, "league", key=key)

        assert (first.status_code, retry.status_code) == (201, 201)
        assert retry.json() == first.json()
        assert client.get("/league/week", headers=player.headers).json()["slots_used"] == 1

    @pytest.mark.parametrize("change", ["mode", "challenge"])
    def test_same_key_with_other_content_is_a_conflict(
        self, client: TestClient, db_session: Session, player: Player, change: str
    ) -> None:
        challenge, other = add_challenge(db_session), add_challenge(db_session)
        key = new_key()
        start(client, player.headers, challenge.id, "league", key=key)

        retry = start(
            client,
            player.headers,
            other.id if change == "challenge" else challenge.id,
            "free" if change == "mode" else "league",
            key=key,
        )

        assert retry.status_code == 409
        assert retry.json()["code"] == "idempotency_key_reused"

    def test_keys_are_per_user(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        make_player: Callable[[], Player],
    ) -> None:
        challenge = add_challenge(db_session)
        key = new_key()

        mine = start(client, player.headers, challenge.id, "league", key=key).json()
        theirs = start(client, make_player().headers, challenge.id, "league", key=key).json()

        assert mine["id"] != theirs["id"]

    @pytest.mark.parametrize("key", [None, "corta", "con espacios y signos!", "x" * 101])
    def test_a_missing_or_malformed_key_is_rejected(
        self, client: TestClient, db_session: Session, player: Player, key: str | None
    ) -> None:
        challenge = add_challenge(db_session)
        headers = dict(player.headers) | ({"Idempotency-Key": key} if key else {})

        response = client.post(
            "/participations",
            json={"challenge_id": str(challenge.id), "mode": "free"},
            headers=headers,
        )

        assert response.status_code == 422


class TestIsolation:
    """Ningún endpoint expone participaciones ni resultados de otros usuarios."""

    def test_another_users_participation_does_not_exist_for_me(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        make_player: Callable[[], Player],
    ) -> None:
        theirs = start(client, make_player().headers, add_challenge(db_session).id, "free").json()

        response = client.get(f"/participations/{theirs['id']}", headers=player.headers)

        assert response.status_code == 404
        assert response.json()["code"] == "participation_not_found"

    def test_lists_week_and_availability_only_show_my_own(
        self,
        client: TestClient,
        db_session: Session,
        player: Player,
        make_player: Callable[[], Player],
    ) -> None:
        other = make_player()
        challenge = add_challenge(db_session)
        start(client, other.headers, challenge.id, "league")
        start(client, other.headers, challenge.id, "free")

        mine = client.get("/participations", headers=player.headers).json()
        week = client.get("/league/week", headers=player.headers).json()
        availability = client.get(
            f"/challenges/{challenge.id}/availability", headers=player.headers
        ).json()

        assert mine["items"] == []
        assert week["slots_used"] == 0
        assert availability["open_participations"] == []
        assert availability["league"]["available"] is True

    def test_responses_never_carry_a_user_id(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        created = start(client, player.headers, add_challenge(db_session).id, "league").json()

        assert "user_id" not in created
        assert str(player.id) not in str(created)


class TestUnavailableChallenges:
    def test_unknown_challenge_is_not_found(self, client: TestClient, player: Player) -> None:
        response = start(client, player.headers, uuid.uuid4(), "free")
        availability = client.get(
            f"/challenges/{uuid.uuid4()}/availability", headers=player.headers
        )

        assert response.status_code == 404
        assert response.json()["code"] == "challenge_not_found"
        assert availability.status_code == 404

    @pytest.mark.parametrize("status", ["archived", "draft"])
    def test_a_retired_challenge_admits_no_new_participations(
        self, client: TestClient, db_session: Session, player: Player, status: str
    ) -> None:
        overrides: dict[str, Any] = draft_fields() if status == "draft" else {"status": status}
        challenge = add_challenge(db_session, **overrides)

        response = start(client, player.headers, challenge.id, "free")
        body = client.get(f"/challenges/{challenge.id}/availability", headers=player.headers).json()

        assert response.status_code == 404
        assert body["league"] == {"available": False, "reason": "challenge_unavailable"}
        assert body["free"] == {"available": False, "reason": "challenge_unavailable"}

    def test_open_participations_of_an_archived_challenge_can_still_be_continued(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        challenge = add_challenge(db_session)
        league = start(client, player.headers, challenge.id, "league").json()
        free = start(client, player.headers, challenge.id, "free").json()
        db_session.execute(
            update(Challenge).where(Challenge.id == challenge.id).values(status="archived")
        )

        body = client.get(f"/challenges/{challenge.id}/availability", headers=player.headers).json()
        mine = client.get("/participations?state=active", headers=player.headers).json()

        assert {p["id"] for p in body["open_participations"]} == {league["id"], free["id"]}
        assert {p["id"] for p in mine["items"]} == {league["id"], free["id"]}
        assert body["league"]["available"] is False


class TestListing:
    def _create(self, client: TestClient, db_session: Session, player: Player, n: int) -> list[str]:
        return [
            start(client, player.headers, add_challenge(db_session).id, "free").json()["id"]
            for _ in range(n)
        ]

    def test_newest_first_with_cursor_pagination(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        created = self._create(client, db_session, player, 5)

        seen: list[str] = []
        cursor: str | None = None
        while True:
            params: dict[str, Any] = {"limit": 2, **({"cursor": cursor} if cursor else {})}
            body = client.get("/participations", headers=player.headers, params=params).json()
            seen += [p["id"] for p in body["items"]]
            cursor = body["next_cursor"]
            if cursor is None:
                break

        assert sorted(seen) == sorted(created)
        assert len(seen) == len(set(seen)) == 5

    def test_the_cursor_is_bound_to_its_state_filter(
        self, client: TestClient, db_session: Session, player: Player
    ) -> None:
        self._create(client, db_session, player, 3)
        cursor = client.get(
            "/participations", headers=player.headers, params={"state": "active", "limit": 1}
        ).json()["next_cursor"]

        for other in ({"state": "finished"}, {}):
            response = client.get(
                "/participations", headers=player.headers, params={"cursor": cursor, **other}
            )
            assert response.status_code == 422
            assert response.json()["code"] == "invalid_cursor"

    def test_state_filters_split_active_and_finished(
        self, client: TestClient, db_session: Session, player: Player, clock: Clock
    ) -> None:
        league = start(client, player.headers, add_challenge(db_session).id, "league").json()
        free = start(client, player.headers, add_challenge(db_session).id, "free").json()

        clock.now = NEXT_MONDAY_UTC
        active = client.get("/participations?state=active", headers=player.headers).json()
        finished = client.get("/participations?state=finished", headers=player.headers).json()

        assert [p["id"] for p in active["items"]] == [free["id"]]
        assert [p["id"] for p in finished["items"]] == [league["id"]]

    @pytest.mark.parametrize("cursor", ["basura", "A" * 201])
    def test_a_malformed_cursor_is_invalid(
        self, client: TestClient, player: Player, cursor: str
    ) -> None:
        response = client.get("/participations", headers=player.headers, params={"cursor": cursor})

        assert response.status_code == 422


class TestAuthAndProfile:
    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("GET", "/league/week"),
            ("GET", "/participations"),
            ("POST", "/participations"),
            ("GET", f"/participations/{uuid.uuid4()}"),
            ("GET", f"/challenges/{uuid.uuid4()}/availability"),
        ],
    )
    def test_requires_a_session(self, client: TestClient, method: str, path: str) -> None:
        assert client.request(method, path).status_code == 401

    def test_a_user_without_profile_cannot_start_a_challenge(
        self, client: TestClient, db_session: Session, auth_headers: Any, clock: Clock
    ) -> None:
        challenge = add_challenge(db_session)

        response = start(client, auth_headers(uuid.uuid4()), challenge.id, "free")

        assert response.status_code == 404
        assert response.json()["code"] == "profile_not_found"
