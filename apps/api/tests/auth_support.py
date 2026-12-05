"""Claves de firma y tokens de prueba, generados localmente (los tests nunca tocan la red).

Imitan a Supabase Auth: JWKS con claves públicas asimétricas (ES256 y RS256) y access tokens
con los claims que valida la API.
"""

import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

import jwt
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from jwt.algorithms import ECAlgorithm, RSAAlgorithm

TEST_SUPABASE_URL = "https://nemea-test.supabase.co"
TEST_ISSUER = f"{TEST_SUPABASE_URL}/auth/v1"
TEST_AUDIENCE = "authenticated"


class AuthHeaders(Protocol):
    """Cabeceras `Authorization` para un usuario; `aal="aal2"` = sesión con segundo factor."""

    def __call__(self, user_id: uuid.UUID, *, aal: str = "aal1") -> dict[str, str]: ...


@dataclass
class SigningKey:
    kid: str
    algorithm: str
    private_key: ec.EllipticCurvePrivateKey | rsa.RSAPrivateKey

    def public_jwk(self) -> dict[str, Any]:
        public = self.private_key.public_key()
        if isinstance(public, ec.EllipticCurvePublicKey):
            jwk: dict[str, Any] = ECAlgorithm.to_jwk(public, as_dict=True)
        else:
            jwk = RSAAlgorithm.to_jwk(public, as_dict=True)
        return jwk | {"kid": self.kid, "alg": self.algorithm, "use": "sig"}


def new_ec_key(kid: str = "ec-key-1") -> SigningKey:
    return SigningKey(kid, "ES256", ec.generate_private_key(ec.SECP256R1()))


def new_rsa_key(kid: str = "rsa-key-1") -> SigningKey:
    return SigningKey(kid, "RS256", rsa.generate_private_key(public_exponent=65537, key_size=2048))


@dataclass
class FakeJwks:
    """Fuente de JWKS en memoria que cuenta cuántas veces se descarga."""

    keys: list[SigningKey]
    calls: int = 0

    def __call__(self) -> dict[str, Any]:
        self.calls += 1
        return {"keys": [key.public_jwk() for key in self.keys]}


def make_token(
    key: SigningKey,
    user_id: uuid.UUID | str,
    *,
    email: str | None = "user@example.com",
    lifetime_seconds: int = 900,
    header_overrides: dict[str, Any] | None = None,
    **claim_overrides: Any,
) -> str:
    now = int(time.time())
    claims: dict[str, Any] = {
        "iss": TEST_ISSUER,
        "aud": TEST_AUDIENCE,
        "sub": str(user_id),
        "role": "authenticated",
        "email": email,
        "iat": now,
        "exp": now + lifetime_seconds,
        "session_id": str(uuid.uuid4()),
        "is_anonymous": False,
        "aal": "aal1",
    }
    claims.update(claim_overrides)
    claims = {name: value for name, value in claims.items() if value is not None}
    headers = {"kid": key.kid} | (header_overrides or {})
    return jwt.encode(claims, key.private_key, algorithm=key.algorithm, headers=headers)


@dataclass
class FakeSupabaseAdmin:
    """Sustituto de la API de administración de Supabase Auth."""

    deleted: list[uuid.UUID] = field(default_factory=list)
    fail_with: Callable[[], Exception] | None = None
    # Usuarios borrados fuera de la API (p. ej. desde el panel de Supabase).
    missing: set[uuid.UUID] = field(default_factory=set)
    lookup_fails_with: Callable[[], Exception] | None = None

    def delete_user(self, user_id: uuid.UUID) -> None:
        if self.fail_with is not None:
            raise self.fail_with()
        self.deleted.append(user_id)

    def user_exists(self, user_id: uuid.UUID) -> bool:
        if self.lookup_fails_with is not None:
            raise self.lookup_fails_with()
        return user_id not in self.missing and user_id not in self.deleted
