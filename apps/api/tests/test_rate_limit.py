import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.rate_limit import RateLimiter
from app.modules.profiles.policy import CURRENT_TERMS_VERSION
from tests.auth_support import AuthHeaders


def test_allows_up_to_the_limit_then_reports_wait_time() -> None:
    now = [100.0]
    limiter = RateLimiter(clock=lambda: now[0])

    results = [limiter.hit("login", "user-1", limit=3, window_seconds=60) for _ in range(4)]

    assert results[:3] == [None, None, None]
    assert results[3] == 60


def test_window_resets_and_keys_are_independent() -> None:
    now = [0.0]
    limiter = RateLimiter(clock=lambda: now[0])
    for _ in range(2):
        limiter.hit("x", "user-1", limit=2, window_seconds=10)

    assert limiter.hit("x", "user-1", limit=2, window_seconds=10) is not None
    assert limiter.hit("x", "user-2", limit=2, window_seconds=10) is None
    assert limiter.hit("y", "user-1", limit=2, window_seconds=10) is None

    now[0] = 10
    assert limiter.hit("x", "user-1", limit=2, window_seconds=10) is None


def test_endpoint_returns_429_with_retry_after(
    client: TestClient, auth_headers: AuthHeaders
) -> None:
    headers = auth_headers(uuid.uuid4())

    statuses = [
        client.get("/usernames/ana_garcia/availability", headers=headers).status_code
        for _ in range(31)
    ]
    blocked = client.get("/usernames/ana_garcia/availability", headers=headers)

    assert statuses[:30] == [200] * 30
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "rate_limited"
    assert int(blocked.headers["Retry-After"]) >= 1


def _profile_body() -> dict[str, object]:
    return {
        "username": "limitada",
        "display_name": "Ana",
        "birth_date": "2000-01-01",
        "terms_version": CURRENT_TERMS_VERSION,
        "terms_accepted": True,
    }


@pytest.mark.parametrize(
    ("endpoint", "limit"),
    [
        pytest.param(("POST", "/me/profile", _profile_body()), 10, id="create-profile"),
        pytest.param(("PATCH", "/me", {"display_name": "Ana"}), 20, id="update-profile"),
        pytest.param(("DELETE", "/me", None), 5, id="delete-account"),
    ],
)
def test_sensitive_endpoints_are_rate_limited_per_user(
    client: TestClient,
    auth_headers: AuthHeaders,
    endpoint: tuple[str, str, dict[str, object] | None],
    limit: int,
) -> None:
    """Límites de ADR 0002 §7: el que supera el cupo recibe 429; otro usuario no se ve afectado."""
    method, path, body = endpoint
    headers = auth_headers(uuid.uuid4())

    statuses = [
        client.request(method, path, json=body, headers=headers).status_code for _ in range(limit)
    ]
    blocked = client.request(method, path, json=body, headers=headers)
    other_user = client.request(method, path, json=body, headers=auth_headers(uuid.uuid4()))

    assert 429 not in statuses
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "rate_limited"
    assert other_user.status_code != 429
