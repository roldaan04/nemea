from collections.abc import Iterator

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.database import get_db


def test_health_returns_ok_and_version(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}


def test_health_ready_checks_the_database(client: TestClient) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_ready_returns_503_with_error_contract_when_db_is_down(app: FastAPI) -> None:
    class BrokenSession(Session):
        def execute(self, *_args: object, **_kwargs: object) -> object:  # type: ignore[override]
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    def broken_db() -> Iterator[Session]:
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "code": "database_unavailable",
        "message": "El servicio no está disponible en este momento.",
        "details": None,
    }
    assert "connection refused" not in response.text


def test_every_response_carries_a_request_id(client: TestClient) -> None:
    generated = client.get("/health")
    propagated = client.get("/health", headers={"X-Request-ID": "abc-123"})
    unsafe = client.get("/health", headers={"X-Request-ID": "bad id\nwith newline"})

    assert len(generated.headers["X-Request-ID"]) == 32
    assert propagated.headers["X-Request-ID"] == "abc-123"
    assert unsafe.headers["X-Request-ID"] != "bad id\nwith newline"
