import uuid

from fastapi.testclient import TestClient

from app.core.rate_limit import RateLimiter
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
