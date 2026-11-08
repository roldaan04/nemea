"""Log de acceso: sin datos personales en la ruta y con el usuario autenticado."""

import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.modules.profiles.policy import CURRENT_TERMS_VERSION
from tests.auth_support import AuthHeaders


def logged_events(caplog: pytest.LogCaptureFixture, event: str) -> list[dict[str, Any]]:
    """Eventos structlog capturados (el mensaje de cada registro es el diccionario del evento)."""
    return [
        record.msg
        for record in caplog.records
        if isinstance(record.msg, dict) and record.msg.get("event") == event
    ]


def app_log_text(caplog: pytest.LogCaptureFixture) -> str:
    """Texto de los logs de la API (sin el log de `httpx2` del propio cliente de pruebas)."""
    return " ".join(str(r.msg) for r in caplog.records if r.name.startswith("app."))


def test_access_log_records_the_route_template_not_the_real_path(
    client: TestClient, auth_headers: AuthHeaders, caplog: pytest.LogCaptureFixture
) -> None:
    """Regresión (auditoría I6): el path real llevaba el username al log."""
    caplog.set_level("INFO")

    client.get("/usernames/pepe_secreto/availability", headers=auth_headers(uuid.uuid4()))

    (access,) = logged_events(caplog, "request_completed")
    assert access["route"] == "/usernames/{username}/availability"
    assert "path" not in access
    assert "pepe_secreto" not in app_log_text(caplog)


def test_unmatched_paths_are_not_logged_verbatim(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("INFO")

    client.get("/usuario/ana@example.com")

    (access,) = logged_events(caplog, "request_completed")
    assert access["route"] is None
    assert access["status_code"] == 404
    assert "ana@example.com" not in app_log_text(caplog)


def test_authenticated_requests_carry_the_user_id_in_every_log(
    client: TestClient, auth_headers: AuthHeaders, caplog: pytest.LogCaptureFixture
) -> None:
    """Regresión (auditoría M3): el `user_id` se ligaba en una copia del contexto del threadpool
    y no llegaba a ningún log."""
    caplog.set_level("INFO")
    user_id = uuid.uuid4()
    body = {
        "username": "con_user_id",
        "display_name": "Ana",
        "birth_date": "2000-01-01",
        "terms_version": CURRENT_TERMS_VERSION,
        "terms_accepted": True,
    }

    client.post("/me/profile", json=body, headers=auth_headers(user_id))

    (created,) = logged_events(caplog, "profile_created")
    (access,) = logged_events(caplog, "request_completed")
    assert created["user_id"] == str(user_id)
    assert access["user_id"] == str(user_id)


def test_the_user_id_does_not_leak_into_the_next_request(
    client: TestClient, auth_headers: AuthHeaders, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("INFO")
    client.get("/me", headers=auth_headers(uuid.uuid4()))
    caplog.clear()

    client.get("/health")

    (access,) = logged_events(caplog, "request_completed")
    assert "user_id" not in access
