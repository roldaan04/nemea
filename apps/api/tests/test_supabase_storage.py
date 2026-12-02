"""Cliente de Supabase Storage (sin red: transporte simulado)."""

import json

import httpx2
import pytest
from pydantic import SecretStr

from app.core.supabase_storage import HttpSupabaseStorage, StorageUnavailableError

SECRET = "sb_secret_unit_test"
API = "https://abc.supabase.co/storage/v1"


def storage_with(handler: httpx2.MockTransport) -> HttpSupabaseStorage:
    return HttpSupabaseStorage(
        "https://abc.supabase.co/", SecretStr(SECRET), "attempt-videos", transport=handler
    )


def test_signed_upload_builds_the_full_url_and_allows_overwrite() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            200, json={"url": "/object/upload/sign/attempt-videos/u/a.mp4?token=abc"}
        )

    signed = storage_with(httpx2.MockTransport(handler)).create_signed_upload("u/a.mp4")

    assert signed.url == f"{API}/object/upload/sign/attempt-videos/u/a.mp4?token=abc"
    request = seen[0]
    assert request.method == "POST"
    assert str(request.url) == f"{API}/object/upload/sign/attempt-videos/u/a.mp4"
    assert request.headers["apikey"] == SECRET
    assert request.headers["authorization"] == f"Bearer {SECRET}"
    assert request.headers["x-upsert"] == "true"


def test_a_signed_upload_without_token_is_an_error() -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json={"url": "/x"}))

    with pytest.raises(StorageUnavailableError):
        storage_with(transport).create_signed_upload("u/a.mp4")


def test_get_object_reads_size_and_type_from_the_listing() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            200,
            json=[
                {"name": "a.mp4.bak", "metadata": {"size": 1, "mimetype": "video/mp4"}},
                {"name": "a.mp4", "metadata": {"size": 2048, "mimetype": "video/mp4"}},
            ],
        )

    stored = storage_with(httpx2.MockTransport(handler)).get_object("u/a.mp4")

    assert stored is not None
    assert (stored.size_bytes, stored.content_type) == (2048, "video/mp4")
    assert json.loads(seen[0].content) == {
        "prefix": "u",
        "search": "a.mp4",
        "limit": 100,
        "offset": 0,
    }


def test_get_object_returns_none_when_missing() -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json=[]))

    assert storage_with(transport).get_object("u/a.mp4") is None


def test_signed_download_url() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert json.loads(request.content) == {"expiresIn": 600, "paths": ["u/a.mp4"]}
        return httpx2.Response(
            200, json=[{"signedURL": "/object/sign/attempt-videos/u/a.mp4?token=t"}]
        )

    url = storage_with(httpx2.MockTransport(handler)).create_signed_download("u/a.mp4", 600)

    assert url == f"{API}/object/sign/attempt-videos/u/a.mp4?token=t"


def test_delete_prefix_lists_and_deletes_every_object() -> None:
    calls: list[tuple[str, object]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        calls.append((request.method, body))
        if request.method == "POST":
            listed = [{"name": "a.mp4"}, {"name": "b.mov"}] if len(calls) == 1 else []
            return httpx2.Response(200, json=listed)
        return httpx2.Response(200, json=[])

    deleted = storage_with(httpx2.MockTransport(handler)).delete_prefix("u")

    assert deleted == 2
    assert calls[1] == ("DELETE", {"prefixes": ["u/a.mp4", "u/b.mov"]})


def test_an_empty_folder_deletes_nothing() -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json=[]))

    assert storage_with(transport).delete_prefix("u") == 0


@pytest.mark.parametrize("status_code", [400, 401, 500])
def test_storage_errors_become_503(status_code: int) -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(status_code, json={}))

    with pytest.raises(StorageUnavailableError):
        storage_with(transport).get_object("u/a.mp4")


def test_network_errors_become_503() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("sin red")

    with pytest.raises(StorageUnavailableError):
        storage_with(httpx2.MockTransport(handler)).create_signed_download("u/a.mp4", 60)
