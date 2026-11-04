"""El formato de error `{code, message, details}` se cumple para cualquier tipo de fallo."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import AppError


@pytest.fixture
def error_client(app: FastAPI) -> Iterator[TestClient]:
    @app.get("/_test/app-error")
    def raise_app_error() -> None:
        raise AppError(
            code="league_slots_exhausted",
            message="Ya has usado tus huecos de Liga de esta semana.",
            status_code=409,
            details={"used": 3},
        )

    @app.get("/_test/validation")
    def validate(count: int) -> dict[str, int]:
        return {"count": count}

    @app.get("/_test/crash")
    def crash() -> None:
        raise RuntimeError("secret internal detail: SELECT * FROM users")

    # raise_server_exceptions=False: comprobamos la respuesta que vería el cliente real.
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def test_app_error_uses_its_code_status_and_details(error_client: TestClient) -> None:
    response = error_client.get("/_test/app-error")

    assert response.status_code == 409
    assert response.json() == {
        "code": "league_slots_exhausted",
        "message": "Ya has usado tus huecos de Liga de esta semana.",
        "details": {"used": 3},
    }
    assert "X-Request-ID" in response.headers


def test_validation_error_lists_fields_without_echoing_input(error_client: TestClient) -> None:
    response = error_client.get("/_test/validation", params={"count": "not-a-number"})

    body = response.json()
    assert response.status_code == 422
    assert body["code"] == "validation_error"
    assert body["details"][0]["loc"] == ["query", "count"]
    assert "not-a-number" not in response.text


def test_unknown_route_returns_not_found_contract(error_client: TestClient) -> None:
    response = error_client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "code": "not_found",
        "message": "No hemos encontrado lo que buscas.",
        "details": None,
    }


def test_unexpected_error_hides_internals(error_client: TestClient) -> None:
    response = error_client.get("/_test/crash")

    assert response.status_code == 500
    assert response.json() == {
        "code": "internal_error",
        "message": "Ha ocurrido un error inesperado. Inténtalo de nuevo más tarde.",
        "details": None,
    }
    assert "SELECT" not in response.text
    assert "X-Request-ID" in response.headers
