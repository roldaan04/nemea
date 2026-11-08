"""Endpoints del catálogo: autenticación, orden, filtros, paginación, destacados y detalle."""

import base64
import json
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.auth_support import TEST_SUPABASE_URL, AuthHeaders
from tests.challenges.factories import add_challenge, draft_fields

MEDIA_URL = f"{TEST_SUPABASE_URL}/storage/v1/object/public/challenge-media"


@pytest.fixture
def headers(auth_headers: AuthHeaders) -> dict[str, str]:
    return auth_headers(uuid.uuid4())


def _get(client: TestClient, path: str, headers: dict[str, str], **params: Any) -> Any:
    response = client.get(path, headers=headers, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def _slugs(items: list[dict[str, Any]]) -> list[str]:
    return [item["slug"] for item in items]


@pytest.mark.parametrize(
    "path", ["/challenges", "/challenges/highlights", f"/challenges/{uuid.uuid4()}"]
)
def test_catalog_requires_a_session(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


class TestList:
    def test_lists_published_challenges_in_catalog_order(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        add_challenge(db_session, slug="tercero", sort_order=30)
        add_challenge(db_session, slug="primero", sort_order=10)
        add_challenge(db_session, slug="segundo", sort_order=20)
        add_challenge(db_session, slug="borrador", title="Borrador", sort_order=5, **draft_fields())

        body = _get(client, "/challenges", headers)

        assert _slugs(body["items"]) == ["primero", "segundo", "tercero"]
        assert body["next_cursor"] is None

    def test_archived_challenges_are_not_listed(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        add_challenge(db_session, slug="archivado", status="archived")

        assert _get(client, "/challenges", headers)["items"] == []

    def test_summary_exposes_the_catalog_contract(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        challenge = add_challenge(
            db_session,
            slug="flexiones",
            metric_kind="count",
            unit_label="flexiones",
            time_limit_seconds=60,
            image_path="challenges/flexiones.jpg",
        )

        (item,) = _get(client, "/challenges", headers)["items"]

        assert item == {
            "id": str(challenge.id),
            "slug": "flexiones",
            "title": challenge.title,
            "short_description": "Descripción corta.",
            "discipline": "strength",
            "difficulty": "medium",
            "league_eligible": True,
            "max_attempts": 2,
            "entry_cost_coins": 100,
            "reward_diamonds": {"min": 10, "max": 50},
            "metric": {
                "kind": "count",
                "better": "higher",
                "unit_label": "flexiones",
                "time_limit_seconds": 60,
            },
            "image_url": f"{MEDIA_URL}/challenges/flexiones.jpg",
        }

    @pytest.mark.parametrize(
        ("league_eligible", "expected"), [("true", ["liga"]), ("false", ["solo-libre"])]
    )
    def test_filters_by_league_eligibility(
        self,
        client: TestClient,
        db_session: Session,
        headers: dict[str, str],
        league_eligible: str,
        expected: list[str],
    ) -> None:
        add_challenge(db_session, slug="liga", league_eligible=True)
        add_challenge(db_session, slug="solo-libre", league_eligible=False)

        body = _get(client, "/challenges", headers, league_eligible=league_eligible)

        assert _slugs(body["items"]) == expected

    def test_paginates_with_ties_in_sort_order_without_gaps_or_duplicates(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        # Mismo sort_order en todos: el desempate por id debe mantener la paginación estable.
        created = [add_challenge(db_session, sort_order=10) for _ in range(5)]
        expected = [c.slug for c in sorted(created, key=lambda c: c.id)]

        pages: list[list[str]] = []
        cursor: str | None = None
        while True:
            params: dict[str, Any] = {"limit": 2}
            if cursor:
                params["cursor"] = cursor
            body = _get(client, "/challenges", headers, **params)
            pages.append(_slugs(body["items"]))
            cursor = body["next_cursor"]
            if cursor is None:
                break

        assert [len(page) for page in pages] == [2, 2, 1]
        assert [slug for page in pages for slug in page] == expected

    def test_no_next_cursor_when_the_page_is_exactly_full(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        add_challenge(db_session, sort_order=1)
        add_challenge(db_session, sort_order=2)

        assert _get(client, "/challenges", headers, limit=2)["next_cursor"] is None

    def test_cursor_from_another_filter_is_invalid(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        for order in range(3):
            add_challenge(db_session, sort_order=order, league_eligible=True)
        cursor = _get(client, "/challenges", headers, league_eligible="true", limit=1)[
            "next_cursor"
        ]

        for other_filter in ({"league_eligible": "false"}, {}):
            response = client.get(
                "/challenges", headers=headers, params={"cursor": cursor, **other_filter}
            )
            assert response.status_code == 422
            assert response.json()["code"] == "invalid_cursor"

    def test_malformed_cursor_is_invalid(self, client: TestClient, headers: dict[str, str]) -> None:
        response = client.get("/challenges", headers=headers, params={"cursor": "basura"})

        assert response.status_code == 422
        assert response.json()["code"] == "invalid_cursor"

    def test_overflowing_cursor_is_invalid_not_a_server_error(
        self, client: TestClient, headers: dict[str, str]
    ) -> None:
        """Regresión (auditoría I3): un `sort_order` fuera de int32 daba 500."""
        payload = {"v": 1, "s": 2**31, "i": str(uuid.uuid4()), "l": None}
        cursor = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()

        response = client.get("/challenges", headers=headers, params={"cursor": cursor})

        assert response.status_code == 422
        assert response.json()["code"] == "invalid_cursor"

    @pytest.mark.parametrize("limit", [0, 51])
    def test_limit_out_of_range_is_a_validation_error(
        self, client: TestClient, headers: dict[str, str], limit: int
    ) -> None:
        response = client.get("/challenges", headers=headers, params={"limit": limit})

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


class TestHighlights:
    def test_route_is_not_captured_by_the_detail_route(
        self, client: TestClient, headers: dict[str, str]
    ) -> None:
        # Si `/{challenge_id}` se declarase antes, «highlights» se leería como UUID → 422.
        response = client.get("/challenges/highlights", headers=headers)

        assert response.status_code == 200
        assert response.json() == {"featured": [], "recommended": []}

    def test_featured_by_rank_and_recommended_without_repeating_them(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        add_challenge(db_session, slug="destacado-2", featured_rank=2, sort_order=1)
        add_challenge(db_session, slug="destacado-1", featured_rank=1, sort_order=2)
        add_challenge(db_session, slug="recomendado-b", sort_order=20)
        add_challenge(db_session, slug="recomendado-a", sort_order=10)
        add_challenge(db_session, slug="borrador", title="Borrador", **draft_fields())

        body = _get(client, "/challenges/highlights", headers)

        assert _slugs(body["featured"]) == ["destacado-1", "destacado-2"]
        assert _slugs(body["recommended"]) == ["recomendado-a", "recomendado-b"]

    def test_lists_are_capped(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        for rank in range(1, 8):
            add_challenge(db_session, featured_rank=rank)
        for order in range(8):
            add_challenge(db_session, sort_order=order)

        body = _get(client, "/challenges/highlights", headers)

        assert len(body["featured"]) == 5
        assert len(body["recommended"]) == 6


class TestDetail:
    def test_returns_the_full_challenge(
        self, client: TestClient, db_session: Session, headers: dict[str, str]
    ) -> None:
        challenge = add_challenge(db_session, rules=["Regla A", "Regla B"])

        body = _get(client, f"/challenges/{challenge.id}", headers)

        assert body["slug"] == challenge.slug
        assert body["rules"] == ["Regla A", "Regla B"]
        assert body["warm_up"] == ["Calentamiento"]
        assert body["safety"] == ["Seguridad"]
        for field in ("format", "scoring", "attempt_end", "validation", "technique"):
            assert body[field]

    @pytest.mark.parametrize("hidden", ["draft", "archived", "unknown"])
    def test_hidden_or_unknown_challenges_are_not_found(
        self, client: TestClient, db_session: Session, headers: dict[str, str], hidden: str
    ) -> None:
        challenge_id = uuid.uuid4()
        if hidden == "draft":
            challenge_id = add_challenge(db_session, title="Borrador", **draft_fields()).id
        elif hidden == "archived":
            challenge_id = add_challenge(db_session, status="archived").id

        response = client.get(f"/challenges/{challenge_id}", headers=headers)

        assert response.status_code == 404
        assert response.json()["code"] == "challenge_not_found"

    def test_malformed_id_is_a_validation_error(
        self, client: TestClient, headers: dict[str, str]
    ) -> None:
        response = client.get("/challenges/no-es-un-uuid", headers=headers)

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"
