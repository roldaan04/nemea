"""Supabase Storage simulado para tests (sin red)."""

from collections.abc import Callable
from dataclasses import dataclass, field

from app.core.supabase_storage import SignedUpload, StoredObject

DEFAULT_VIDEO_BYTES = 5 * 1024 * 1024
_TYPES = {"mp4": "video/mp4", "mov": "video/quicktime"}


@dataclass
class FakeSupabaseStorage:
    """Objetos en memoria.

    Con `auto_upload` (por defecto), firmar una subida simula que la app sube el vídeo justo
    después (5 MB, tipo según la extensión). Los tests de vídeo ausente lo desactivan.
    """

    objects: dict[str, StoredObject] = field(default_factory=dict)
    auto_upload: bool = True
    upload_size_bytes: int = DEFAULT_VIDEO_BYTES
    upload_content_type: str | None = None
    signed_uploads: list[str] = field(default_factory=list)
    deleted_prefixes: list[str] = field(default_factory=list)
    fail_with: Callable[[], Exception] | None = None

    def create_signed_upload(self, path: str) -> SignedUpload:
        self._maybe_fail()
        self.signed_uploads.append(path)
        if self.auto_upload:
            self.put(path, self.upload_size_bytes, self.upload_content_type)
        return SignedUpload(url=f"https://storage.test/upload/{path}?token=t", path=path)

    def get_object(self, path: str) -> StoredObject | None:
        self._maybe_fail()
        return self.objects.get(path)

    def create_signed_download(self, path: str, expires_in_seconds: int) -> str:
        self._maybe_fail()
        return f"https://storage.test/download/{path}?expires={expires_in_seconds}"

    def delete_prefix(self, prefix: str) -> int:
        self._maybe_fail()
        self.deleted_prefixes.append(prefix)
        doomed = [path for path in self.objects if path.startswith(f"{prefix}/")]
        for path in doomed:
            del self.objects[path]
        return len(doomed)

    def put(self, path: str, size_bytes: int, content_type: str | None = None) -> None:
        extension = path.rsplit(".", 1)[-1]
        self.objects[path] = StoredObject(
            path=path, size_bytes=size_bytes, content_type=content_type or _TYPES.get(extension)
        )

    def _maybe_fail(self) -> None:
        if self.fail_with is not None:
            raise self.fail_with()
