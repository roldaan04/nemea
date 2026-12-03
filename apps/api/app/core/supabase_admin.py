"""Cliente mínimo de la API de administración de Supabase Auth (solo backend).

Usa la clave secreta (`sb_secret_…`), que NO es un JWT: según la documentación de Supabase se
envía en la cabecera `apikey`, nunca como `Authorization: Bearer`. La clave no se registra.
"""

import uuid
from typing import Protocol

import httpx2
import structlog
from fastapi import status
from pydantic import SecretStr

from app.core.errors import AppError

logger = structlog.get_logger(__name__)

ADMIN_HTTP_TIMEOUT_SECONDS = 10.0
USER_NOT_FOUND_CODE = "user_not_found"


class SupabaseAdminError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="auth_admin_unavailable",
            message="No hemos podido completar la operación ahora mismo. Inténtalo más tarde.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class SupabaseAdmin(Protocol):
    def delete_user(self, user_id: uuid.UUID) -> None:
        """Borra el usuario de Supabase Auth. Idempotente: si ya no existe, no falla."""

    def user_exists(self, user_id: uuid.UUID) -> bool:
        """`False` solo si Supabase confirma que el usuario no existe (`user_not_found`).

        Raises:
            SupabaseAdminError: ante cualquier otra respuesta o fallo de red. Quien llama decide
                qué hacer sin la respuesta; nunca debe interpretarse como «no existe».
        """


class HttpSupabaseAdmin:
    def __init__(
        self,
        base_url: str,
        secret_key: SecretStr,
        timeout: float = ADMIN_HTTP_TIMEOUT_SECONDS,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._secret_key = secret_key
        self._timeout = timeout
        self._transport = transport

    def delete_user(self, user_id: uuid.UUID) -> None:
        url = f"{self._base_url}/auth/v1/admin/users/{user_id}"
        headers = {"apikey": self._secret_key.get_secret_value()}
        try:
            with httpx2.Client(timeout=self._timeout, transport=self._transport) as client:
                response = client.delete(url, headers=headers)
        except httpx2.HTTPError as exc:
            logger.warning("auth_admin_request_failed", error_type=type(exc).__name__)
            raise SupabaseAdminError from exc

        if response.status_code == status.HTTP_404_NOT_FOUND:
            logger.info("auth_user_already_deleted", user_id=str(user_id))
            return
        if response.is_error:
            logger.warning("auth_admin_rejected", status_code=response.status_code)
            raise SupabaseAdminError

    def user_exists(self, user_id: uuid.UUID) -> bool:
        url = f"{self._base_url}/auth/v1/admin/users/{user_id}"
        headers = {"apikey": self._secret_key.get_secret_value()}
        try:
            with httpx2.Client(timeout=self._timeout, transport=self._transport) as client:
                response = client.get(url, headers=headers)
        except httpx2.HTTPError as exc:
            logger.warning("auth_admin_request_failed", error_type=type(exc).__name__)
            raise SupabaseAdminError from exc

        if response.status_code == status.HTTP_200_OK:
            return True
        # Un 404 genérico (URL mal configurada, proxy) NO prueba que el usuario no exista: borrar
        # datos por eso sería grave. Solo vale el código explícito de Supabase Auth.
        if response.status_code == status.HTTP_404_NOT_FOUND and _error_code(response) == (
            USER_NOT_FOUND_CODE
        ):
            return False
        logger.warning("auth_admin_rejected", status_code=response.status_code)
        raise SupabaseAdminError


def _error_code(response: httpx2.Response) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    code = body.get("error_code") if isinstance(body, dict) else None
    return code if isinstance(code, str) else None
