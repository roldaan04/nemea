"""Cliente mínimo de Supabase Storage para los vídeos de los intentos (solo backend).

Los vídeos van a un bucket **privado**. El móvil nunca recibe la clave: la API firma una URL de
subida de corta duración para una ruta concreta y, al confirmar, comprueba el objeto en Storage.
La clave secreta (`sb_secret_…`) se envía en `apikey` (y como Bearer, que exige Storage) y nunca se
registra.

Endpoints usados (storage-js, verificado con Context7):
- `POST /storage/v1/object/upload/sign/{bucket}/{path}` → `{url: "/object/upload/sign/...?token="}`
- `POST /storage/v1/object/list/{bucket}` `{prefix, search, limit}` → objetos con `metadata`
- `POST /storage/v1/object/sign/{bucket}` `{expiresIn, paths}` → `[{signedURL, path, error}]`
- `DELETE /storage/v1/object/{bucket}` `{prefixes}` → objetos borrados
"""

from dataclasses import dataclass
from typing import Any, Protocol

import httpx2
import structlog
from fastapi import status
from pydantic import SecretStr

from app.core.errors import AppError

logger = structlog.get_logger(__name__)

STORAGE_HTTP_TIMEOUT_SECONDS = 15.0
_LIST_PAGE = 1000


class StorageUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="storage_unavailable",
            message="No hemos podido acceder a los vídeos ahora mismo. Inténtalo más tarde.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


@dataclass(frozen=True, slots=True)
class SignedUpload:
    """URL completa para subir con `PUT` el archivo en bruto a una ruta concreta."""

    url: str
    path: str


@dataclass(frozen=True, slots=True)
class StoredObject:
    path: str
    size_bytes: int
    content_type: str | None


class SupabaseStorage(Protocol):
    def create_signed_upload(self, path: str) -> SignedUpload:
        """URL de subida firmada (sobrescribible mientras el intento está en curso)."""

    def get_object(self, path: str) -> StoredObject | None:
        """Metadatos del objeto, o `None` si no existe."""

    def create_signed_download(self, path: str, expires_in_seconds: int) -> str:
        """URL de descarga firmada de corta duración (solo revisores)."""

    def delete_prefix(self, prefix: str) -> int:
        """Borra todos los objetos bajo `prefix/` (un nivel). Devuelve cuántos borró."""


class HttpSupabaseStorage:
    def __init__(
        self,
        base_url: str,
        secret_key: SecretStr,
        bucket: str,
        timeout: float = STORAGE_HTTP_TIMEOUT_SECONDS,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        self._api = f"{base_url.rstrip('/')}/storage/v1"
        self._secret_key = secret_key
        self._bucket = bucket
        self._timeout = timeout
        self._transport = transport

    def create_signed_upload(self, path: str) -> SignedUpload:
        data = self._request(
            "POST",
            f"/object/upload/sign/{self._bucket}/{path}",
            json={},
            extra_headers={"x-upsert": "true"},
        )
        relative = data.get("url") if isinstance(data, dict) else None
        if not isinstance(relative, str) or "token=" not in relative:
            logger.warning("storage_signed_upload_without_token")
            raise StorageUnavailableError
        return SignedUpload(url=f"{self._api}{relative}", path=path)

    def get_object(self, path: str) -> StoredObject | None:
        folder, _, name = path.rpartition("/")
        data = self._request(
            "POST",
            f"/object/list/{self._bucket}",
            json={"prefix": folder, "search": name, "limit": 100, "offset": 0},
        )
        for item in data if isinstance(data, list) else []:
            if isinstance(item, dict) and item.get("name") == name:
                metadata = item.get("metadata") or {}
                size = metadata.get("size")
                if not isinstance(size, int):
                    return None
                mimetype = metadata.get("mimetype")
                return StoredObject(
                    path=path,
                    size_bytes=size,
                    content_type=mimetype if isinstance(mimetype, str) else None,
                )
        return None

    def create_signed_download(self, path: str, expires_in_seconds: int) -> str:
        data = self._request(
            "POST",
            f"/object/sign/{self._bucket}",
            json={"expiresIn": expires_in_seconds, "paths": [path]},
        )
        first = data[0] if isinstance(data, list) and data else {}
        signed = first.get("signedURL") if isinstance(first, dict) else None
        if not isinstance(signed, str):
            logger.warning("storage_signed_download_missing")
            raise StorageUnavailableError
        return f"{self._api}{signed}"

    def delete_prefix(self, prefix: str) -> int:
        deleted = 0
        while True:
            data = self._request(
                "POST",
                f"/object/list/{self._bucket}",
                json={"prefix": prefix, "limit": _LIST_PAGE, "offset": 0},
            )
            names = [
                f"{prefix}/{item['name']}"
                for item in (data if isinstance(data, list) else [])
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            ]
            if not names:
                return deleted
            self._request("DELETE", f"/object/{self._bucket}", json={"prefixes": names})
            deleted += len(names)
            if len(names) < _LIST_PAGE:
                return deleted

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
    ) -> Any:
        key = self._secret_key.get_secret_value()
        headers = {"apikey": key, "Authorization": f"Bearer {key}", **(extra_headers or {})}
        try:
            with httpx2.Client(timeout=self._timeout, transport=self._transport) as client:
                response = client.request(method, f"{self._api}{path}", json=json, headers=headers)
        except httpx2.HTTPError as exc:
            logger.warning("storage_request_failed", error_type=type(exc).__name__)
            raise StorageUnavailableError from exc
        if response.is_error:
            logger.warning("storage_rejected", status_code=response.status_code)
            raise StorageUnavailableError
        return response.json()
