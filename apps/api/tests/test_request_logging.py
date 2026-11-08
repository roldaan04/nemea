"""Log de acceso: sin datos personales en la ruta registrada."""

import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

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
