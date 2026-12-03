"""Cliente de la API de administración de Supabase Auth (sin red: transporte simulado)."""

import uuid

import httpx2
import pytest
from pydantic import SecretStr

from app.core.supabase_admin import HttpSupabaseAdmin, SupabaseAdminError

USER_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
SECRET = "sb_secret_unit_test"


def admin_with(handler: httpx2.MockTransport) -> HttpSupabaseAdmin:
    return HttpSupabaseAdmin("https://abc.supabase.co/", SecretStr(SECRET), transport=handler)


def test_delete_user_sends_secret_in_apikey_header_not_bearer() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    admin_with(httpx2.MockTransport(handler)).delete_user(USER_ID)

    request = seen[0]
    assert request.method == "DELETE"
    assert str(request.url) == f"https://abc.supabase.co/auth/v1/admin/users/{USER_ID}"
    assert request.headers["apikey"] == SECRET
    assert "authorization" not in request.headers


def test_already_deleted_user_is_not_an_error() -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(404))

    admin_with(transport).delete_user(USER_ID)  # no lanza: idempotente


@pytest.mark.parametrize("status_code", [401, 403, 500, 502])
def test_rejections_become_service_unavailable(status_code: int) -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(status_code))

    with pytest.raises(SupabaseAdminError):
        admin_with(transport).delete_user(USER_ID)


def test_network_errors_become_service_unavailable() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("unreachable", request=request)

    with pytest.raises(SupabaseAdminError):
        admin_with(httpx2.MockTransport(handler)).delete_user(USER_ID)


class TestUserExists:
    def test_existing_user(self) -> None:
        seen: list[httpx2.Request] = []

        def handler(request: httpx2.Request) -> httpx2.Response:
            seen.append(request)
            return httpx2.Response(200, json={"id": str(USER_ID)})

        assert admin_with(httpx2.MockTransport(handler)).user_exists(USER_ID) is True
        assert seen[0].method == "GET"
        assert seen[0].headers["apikey"] == SECRET

    def test_missing_only_with_supabase_user_not_found_code(self) -> None:
        transport = httpx2.MockTransport(
            lambda request: httpx2.Response(
                404, json={"code": 404, "error_code": "user_not_found", "msg": "User not found"}
            )
        )

        assert admin_with(transport).user_exists(USER_ID) is False

    @pytest.mark.parametrize(
        "response",
        [
            httpx2.Response(404),  # 404 genérico: URL mal configurada, no prueba nada
            httpx2.Response(404, text="<html>Not found</html>"),
            httpx2.Response(404, json={"error_code": "other"}),
            httpx2.Response(401),
            httpx2.Response(500),
        ],
    )
    def test_anything_else_is_not_proof_of_absence(self, response: httpx2.Response) -> None:
        transport = httpx2.MockTransport(lambda request: response)

        with pytest.raises(SupabaseAdminError):
            admin_with(transport).user_exists(USER_ID)

    def test_network_errors_become_service_unavailable(self) -> None:
        def handler(request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("unreachable", request=request)

        with pytest.raises(SupabaseAdminError):
            admin_with(httpx2.MockTransport(handler)).user_exists(USER_ID)
