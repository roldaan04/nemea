"""Validación de access tokens de Supabase Auth (firma JWKS, claims y dependencia HTTP)."""

import base64
import json
import threading
import time
import uuid
from dataclasses import dataclass
from typing import Any

import httpx2
import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.auth import (
    AuthUnavailableError,
    InvalidTokenError,
    JwksCache,
    TokenExpiredError,
    TokenVerifier,
    http_jwks_fetcher,
)
from tests.auth_support import (
    TEST_AUDIENCE,
    TEST_ISSUER,
    FakeJwks,
    SigningKey,
    make_token,
    new_ec_key,
)

USER_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")


@dataclass
class FlakyJwks:
    """JWKS que puede tardar y fallar como un Supabase caído."""

    inner: FakeJwks
    failing: bool = False
    delay_seconds: float = 0.0
    calls: int = 0

    def __call__(self) -> dict[str, Any]:
        self.calls += 1
        if self.calls > 1 and self.delay_seconds:
            time.sleep(self.delay_seconds)
        if self.failing:
            raise AuthUnavailableError
        return self.inner()


def verifier_for(jwks: FakeJwks) -> TokenVerifier:
    return TokenVerifier(JwksCache(jwks, ttl_seconds=600), TEST_ISSUER, TEST_AUDIENCE)


@pytest.fixture
def verifier(fake_jwks: FakeJwks) -> TokenVerifier:
    return verifier_for(fake_jwks)


@pytest.mark.parametrize("key_fixture", ["ec_key", "rsa_key"])
def test_accepts_valid_tokens_signed_with_es256_and_rs256(
    key_fixture: str, request: pytest.FixtureRequest, verifier: TokenVerifier
) -> None:
    key: SigningKey = request.getfixturevalue(key_fixture)

    user = verifier.verify(make_token(key, USER_ID, email="ana@example.com"))

    assert user.id == USER_ID
    assert user.email == "ana@example.com"


def test_rejects_expired_token(ec_key: SigningKey, verifier: TokenVerifier) -> None:
    token = make_token(ec_key, USER_ID, lifetime_seconds=-120)

    with pytest.raises(TokenExpiredError):
        verifier.verify(token)


@pytest.mark.parametrize(
    ("claims", "reason"),
    [
        ({"iss": "https://evil.example.com/auth/v1"}, "InvalidIssuerError"),
        ({"aud": "anon"}, "InvalidAudienceError"),
        ({"role": "anon"}, "not_authenticated_role"),
        ({"is_anonymous": True}, "not_authenticated_role"),
        ({"sub": "not-a-uuid"}, "invalid_sub"),
    ],
)
def test_rejects_tokens_with_invalid_claims(
    claims: dict[str, Any], reason: str, ec_key: SigningKey, verifier: TokenVerifier
) -> None:
    """Cada claim se rechaza por su propia comprobación (no por otra que falle antes)."""
    with pytest.raises(InvalidTokenError) as error:
        verifier.verify(make_token(ec_key, USER_ID, **claims))

    assert error.value.reason == reason


def test_rejects_token_missing_required_claim(ec_key: SigningKey, verifier: TokenVerifier) -> None:
    token = make_token(ec_key, USER_ID, iat=None)

    with pytest.raises(InvalidTokenError):
        verifier.verify(token)


def test_rejects_token_signed_by_a_key_not_in_jwks(verifier: TokenVerifier) -> None:
    impostor = new_ec_key(kid="ec-key-1")  # mismo kid, otra clave privada

    with pytest.raises(InvalidTokenError):
        verifier.verify(make_token(impostor, USER_ID))


def test_rejects_hs256_token_even_with_known_kid(
    ec_key: SigningKey, verifier: TokenVerifier
) -> None:
    token = jwt.encode(
        {"sub": str(USER_ID), "iss": TEST_ISSUER, "aud": TEST_AUDIENCE},
        "shared-secret-that-must-never-be-accepted-by-api",
        algorithm="HS256",
        headers={"kid": ec_key.kid},
    )

    with pytest.raises(InvalidTokenError) as error:
        verifier.verify(token)
    assert error.value.reason == "algorithm_not_allowed"


def _unsigned_token(header: dict[str, Any], claims: dict[str, Any]) -> str:
    def b64(data: dict[str, Any]) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()

    return f"{b64(header)}.{b64(claims)}."


def test_rejects_alg_none(ec_key: SigningKey, verifier: TokenVerifier) -> None:
    token = _unsigned_token(
        {"alg": "none", "kid": ec_key.kid},
        {"sub": str(USER_ID), "iss": TEST_ISSUER, "aud": TEST_AUDIENCE, "role": "authenticated"},
    )

    with pytest.raises(InvalidTokenError):
        verifier.verify(token)


def test_rejects_header_algorithm_that_does_not_match_the_key(
    rsa_key: SigningKey, ec_key: SigningKey, verifier: TokenVerifier
) -> None:
    # Firmado con RSA pero apuntando al kid de la clave EC: no debe aceptarse.
    token = make_token(rsa_key, USER_ID, header_overrides={"kid": ec_key.kid})

    with pytest.raises(InvalidTokenError):
        verifier.verify(token)


@pytest.mark.parametrize("token", ["", "abc", "a.b.c"])
def test_rejects_malformed_tokens(token: str, verifier: TokenVerifier) -> None:
    with pytest.raises(InvalidTokenError):
        verifier.verify(token)


class TestJwksCache:
    def test_downloads_once_while_fresh(self, ec_key: SigningKey) -> None:
        jwks = FakeJwks(keys=[ec_key])
        verifier = verifier_for(jwks)

        for _ in range(5):
            verifier.verify(make_token(ec_key, USER_ID))

        assert jwks.calls == 1

    def test_refetches_after_ttl(self, ec_key: SigningKey) -> None:
        now = [0.0]
        jwks = FakeJwks(keys=[ec_key])
        cache = JwksCache(jwks, ttl_seconds=600, clock=lambda: now[0])

        cache.get_key(ec_key.kid)
        now[0] = 601
        cache.get_key(ec_key.kid)

        assert jwks.calls == 2

    def test_unknown_kid_triggers_one_rate_limited_refetch(self, ec_key: SigningKey) -> None:
        now = [0.0]
        jwks = FakeJwks(keys=[ec_key])
        cache = JwksCache(jwks, ttl_seconds=600, refresh_cooldown_seconds=30, clock=lambda: now[0])
        cache.get_key(ec_key.kid)

        now[0] = 10  # dentro del enfriamiento: un kid inventado no fuerza descargas
        with pytest.raises(InvalidTokenError):
            cache.get_key("forged-kid")
        assert jwks.calls == 1

        rotated = new_ec_key(kid="ec-key-2")
        jwks.keys.append(rotated)
        now[0] = 45  # pasado el enfriamiento: rotación de claves detectada
        assert cache.get_key("ec-key-2") is not None
        assert jwks.calls == 2

    def test_failed_refresh_keeps_serving_cached_keys(self, ec_key: SigningKey) -> None:
        """Regresión (auditoría I2): caída de Supabase al renovar: se usan las claves en caché."""
        now = [0.0]
        jwks = FlakyJwks(FakeJwks(keys=[ec_key]))
        cache = JwksCache(jwks, ttl_seconds=600, clock=lambda: now[0])
        cache.get_key(ec_key.kid)

        jwks.failing = True
        now[0] = 601

        assert cache.get_key(ec_key.kid) is not None
        assert jwks.calls == 2

    def test_failed_download_is_not_retried_until_the_cooldown(self) -> None:
        """Regresión (auditoría I2): sin espera tras un fallo, cada petición volvía a descargar."""
        now = [0.0]
        jwks = FlakyJwks(FakeJwks(keys=[]), failing=True)
        cache = JwksCache(jwks, ttl_seconds=600, refresh_cooldown_seconds=30, clock=lambda: now[0])

        for _ in range(3):
            with pytest.raises(AuthUnavailableError):
                cache.get_key("any")
        assert jwks.calls == 1

        now[0] = 30
        with pytest.raises(AuthUnavailableError):
            cache.get_key("any")
        assert jwks.calls == 2

    def test_slow_download_does_not_block_requests_with_cached_keys(
        self, ec_key: SigningKey
    ) -> None:
        """Regresión (auditoría I2): la descarga ocurría dentro del lock global y las peticiones
        esperaban en fila el timeout de cada una."""
        now = [0.0]
        jwks = FlakyJwks(FakeJwks(keys=[ec_key]), delay_seconds=0.5)
        cache = JwksCache(jwks, ttl_seconds=600, clock=lambda: now[0])
        cache.get_key(ec_key.kid)
        jwks.failing = True
        now[0] = 601
        latencies: list[float] = []

        def request() -> None:
            started = time.perf_counter()
            cache.get_key(ec_key.kid)
            latencies.append(time.perf_counter() - started)

        threads = [threading.Thread(target=request) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        assert len(latencies) == 8
        assert jwks.calls == 2  # una descarga inicial y una sola renovación
        assert sorted(latencies)[6] < 0.25  # solo quien descarga espera

    def test_http_fetcher_returns_keys(self) -> None:
        transport = httpx2.MockTransport(
            lambda request: httpx2.Response(200, json={"keys": [{"kid": "k"}]})
        )

        fetch = http_jwks_fetcher("https://abc.supabase.co/jwks", transport=transport)

        assert fetch() == {"keys": [{"kid": "k"}]}

    @pytest.mark.parametrize(
        "response",
        [httpx2.Response(500), httpx2.Response(200, content=b"not json")],
    )
    def test_http_fetcher_failures_become_auth_unavailable(self, response: httpx2.Response) -> None:
        transport = httpx2.MockTransport(lambda request: response)
        fetch = http_jwks_fetcher("https://abc.supabase.co/jwks", transport=transport)

        with pytest.raises(AuthUnavailableError):
            fetch()


class TestCurrentUserDependency:
    def test_missing_authorization_returns_401_with_challenge(self, client: TestClient) -> None:
        response = client.get("/me")

        assert response.status_code == 401
        assert response.json()["code"] == "invalid_token"
        assert response.headers["WWW-Authenticate"].startswith("Bearer")

    def test_expired_token_returns_token_expired(
        self, client: TestClient, ec_key: SigningKey
    ) -> None:
        token = make_token(ec_key, USER_ID, lifetime_seconds=-120)

        response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

        assert response.status_code == 401
        assert response.json()["code"] == "token_expired"

    def test_error_never_reveals_the_rejection_reason(
        self, client: TestClient, ec_key: SigningKey
    ) -> None:
        token = make_token(ec_key, USER_ID, aud="anon")

        response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

        assert response.status_code == 401
        assert "aud" not in response.text.lower()
