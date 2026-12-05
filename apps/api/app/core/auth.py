"""Autenticación: validación de los access tokens (JWT) emitidos por Supabase Auth.

- La firma se comprueba con las claves públicas del JWKS del proyecto (claves asimétricas).
  Solo se aceptan ES256 y RS256: nunca HS256 (secreto compartido) ni `none`.
- Se comprueban `iss`, `aud`, `exp`, `iat`, `sub` (UUID) y `role == "authenticated"`.
- `aal` (nivel de autenticación de Supabase: `aal1` contraseña, `aal2` con segundo factor) se
  conserva para que los endpoints sensibles (panel de revisión, ADR 0012) exijan MFA.
- El JWKS se cachea como mucho 10 min (lo que cachea el edge de Supabase) para no romper la
  rotación de claves. Un `kid` desconocido provoca una nueva descarga, limitada para que un
  token inventado no pueda forzar peticiones continuas a Supabase.
"""

import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any

import httpx2
import jwt
import structlog
from fastapi import Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import AppError

logger = structlog.get_logger(__name__)

ALLOWED_ALGORITHMS = frozenset({"ES256", "RS256"})
# Margen para pequeñas diferencias de reloj entre Supabase y la API.
CLOCK_SKEW_LEEWAY_SECONDS = 30
# Tiempo mínimo entre dos descargas del JWKS provocadas por un `kid` desconocido.
JWKS_REFRESH_COOLDOWN_SECONDS = 30
JWKS_HTTP_TIMEOUT_SECONDS = 5.0

_BEARER_CHALLENGE = {"WWW-Authenticate": 'Bearer realm="nemea"'}

JwksFetcher = Callable[[], dict[str, Any]]


class InvalidTokenError(AppError):
    def __init__(self, reason: str) -> None:
        super().__init__(
            code="invalid_token",
            message="Tu sesión no es válida. Vuelve a iniciar sesión.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers=_BEARER_CHALLENGE,
        )
        # Solo para logs: nunca se envía al cliente.
        self.reason = reason


class TokenExpiredError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="token_expired",
            message="Tu sesión ha caducado. Vuelve a iniciar sesión.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers=_BEARER_CHALLENGE,
        )


class AuthUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="auth_unavailable",
            message="No podemos verificar tu sesión ahora mismo. Inténtalo en unos minutos.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    """Usuario autenticado extraído de un token válido."""

    id: uuid.UUID
    email: str | None
    aal: str | None = None

    @property
    def has_mfa(self) -> bool:
        """La sesión se abrió con segundo factor (TOTP) además de la contraseña."""
        return self.aal == "aal2"


def http_jwks_fetcher(
    url: str,
    timeout: float = JWKS_HTTP_TIMEOUT_SECONDS,
    transport: httpx2.BaseTransport | None = None,
) -> JwksFetcher:
    """Descarga el JWKS por HTTP. Cualquier fallo se traduce en `AuthUnavailableError`."""

    def fetch() -> dict[str, Any]:
        try:
            with httpx2.Client(timeout=timeout, transport=transport) as client:
                response = client.get(url)
            response.raise_for_status()
            data: dict[str, Any] = response.json()
        except (httpx2.HTTPError, ValueError) as exc:
            logger.warning("jwks_fetch_failed", error_type=type(exc).__name__)
            raise AuthUnavailableError from exc
        return data

    return fetch


class JwksCache:
    """Caché de claves públicas por `kid`, segura entre hilos (los endpoints son síncronos).

    Resistente a caídas de Supabase (auditoría I2):
    - La descarga ocurre fuera del lock de estado y solo la hace un hilo a la vez. Quien ya
      tiene claves en caché no espera a esa descarga: usa las que hay.
    - Si la descarga falla, se siguen usando las claves cacheadas (los tokens siguen
      verificándose por firma y `exp`) y no se reintenta hasta pasado el enfriamiento.
    - Solo sin ninguna clave (arranque con Supabase caído) se responde 503 `auth_unavailable`.
    """

    def __init__(
        self,
        fetch: JwksFetcher,
        ttl_seconds: float,
        refresh_cooldown_seconds: float = JWKS_REFRESH_COOLDOWN_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._fetch = fetch
        self._ttl = ttl_seconds
        self._cooldown = refresh_cooldown_seconds
        self._clock = clock
        # Protege el estado (rápido, nunca se mantiene durante una descarga).
        self._state_lock = threading.Lock()
        # Garantiza una sola descarga a la vez.
        self._download_lock = threading.Lock()
        self._keys: dict[str, jwt.PyJWK] = {}
        self._fetched_at: float | None = None
        self._attempted_at: float | None = None

    def get_key(self, kid: str) -> jwt.PyJWK:
        """Clave pública para `kid`.

        Raises:
            InvalidTokenError: el JWKS no contiene ese `kid`.
            AuthUnavailableError: no hay ninguna clave y el JWKS no se puede descargar.
        """
        if self._needs_refresh(kid):
            self._refresh(kid)
        with self._state_lock:
            key = self._keys.get(kid)
            has_keys = bool(self._keys)
            ever_fetched = self._fetched_at is not None
        if key is not None:
            return key
        if not has_keys and not ever_fetched:
            raise AuthUnavailableError
        raise InvalidTokenError("unknown_kid")

    def _needs_refresh(self, kid: str) -> bool:
        with self._state_lock:
            now = self._clock()
            if self._attempted_at is not None and now - self._attempted_at < self._cooldown:
                return False  # descarga reciente (correcta o fallida): no insistir
            if self._fetched_at is None or now - self._fetched_at >= self._ttl:
                return True
            # Posible rotación de claves.
            return kid not in self._keys

    def _refresh(self, kid: str) -> None:
        with self._state_lock:
            has_keys = bool(self._keys)
        # Con claves en caché no se espera a la descarga de otro hilo: se usan las que hay.
        if not self._download_lock.acquire(blocking=not has_keys):
            return
        try:
            if not self._needs_refresh(kid):
                return  # otro hilo acaba de descargar
            with self._state_lock:
                self._attempted_at = self._clock()
            try:
                keys = self._parse(self._fetch())
            except AuthUnavailableError:
                logger.warning("jwks_refresh_failed", serving_cached_keys=has_keys)
                return
            with self._state_lock:
                self._keys = keys
                self._fetched_at = self._attempted_at
        finally:
            self._download_lock.release()

    @staticmethod
    def _parse(jwks: dict[str, Any]) -> dict[str, jwt.PyJWK]:
        keys: dict[str, jwt.PyJWK] = {}
        for jwk in jwks.get("keys", []):
            kid = jwk.get("kid")
            if not kid:
                continue
            try:
                keys[kid] = jwt.PyJWK(jwk)
            except jwt.PyJWKError:
                logger.warning("jwks_key_ignored", kid=kid)
        return keys


class TokenVerifier:
    """Verifica access tokens de Supabase Auth y devuelve el usuario autenticado."""

    def __init__(self, jwks: JwksCache, issuer: str, audience: str) -> None:
        self._jwks = jwks
        self._issuer = issuer
        self._audience = audience

    def verify(self, token: str) -> AuthenticatedUser:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise InvalidTokenError("malformed") from exc

        algorithm = header.get("alg")
        kid = header.get("kid")
        if algorithm not in ALLOWED_ALGORITHMS:
            raise InvalidTokenError("algorithm_not_allowed")
        if not isinstance(kid, str):
            raise InvalidTokenError("missing_kid")

        key = self._jwks.get_key(kid)
        if key.algorithm_name != algorithm:
            raise InvalidTokenError("algorithm_key_mismatch")

        try:
            claims = jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                audience=self._audience,
                issuer=self._issuer,
                leeway=CLOCK_SKEW_LEEWAY_SECONDS,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise TokenExpiredError from exc
        except jwt.PyJWTError as exc:
            raise InvalidTokenError(type(exc).__name__) from exc

        return self._user_from_claims(claims)

    @staticmethod
    def _user_from_claims(claims: dict[str, Any]) -> AuthenticatedUser:
        if claims.get("role") != "authenticated" or claims.get("is_anonymous") is True:
            raise InvalidTokenError("not_authenticated_role")
        try:
            user_id = uuid.UUID(str(claims["sub"]))
        except ValueError as exc:
            raise InvalidTokenError("invalid_sub") from exc
        email = claims.get("email")
        aal = claims.get("aal")
        return AuthenticatedUser(
            id=user_id,
            email=email if isinstance(email, str) else None,
            aal=aal if isinstance(aal, str) else None,
        )


# auto_error=False: devolvemos nuestro propio error con el contrato {code, message, details}.
_bearer_scheme = HTTPBearer(auto_error=False, description="Access token de Supabase Auth")


def _verify_bearer_token(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> AuthenticatedUser:
    """Verifica el token. Síncrona: corre en el threadpool porque puede descargar el JWKS."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise InvalidTokenError("missing_credentials")
    verifier: TokenVerifier = request.app.state.token_verifier
    try:
        return verifier.verify(credentials.credentials)
    except InvalidTokenError as exc:
        logger.info("token_rejected", reason=exc.reason)
        raise


async def get_current_user(
    user: Annotated[AuthenticatedUser, Depends(_verify_bearer_token)],
) -> AuthenticatedUser:
    """Dependencia FastAPI: usuario autenticado o 401. Liga su id a los logs de la petición.

    Es `async` a propósito: se ejecuta en la tarea de la petición, así que el `user_id` llega al
    endpoint, a los servicios y al log de acceso. Ligado desde una dependencia síncrona se perdía
    en la copia del contexto del threadpool (auditoría M3). El middleware lo desliga al terminar.
    """
    structlog.contextvars.bind_contextvars(user_id=str(user.id))
    return user


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
