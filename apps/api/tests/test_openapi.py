"""El contrato OpenAPI versionado (del que el móvil genera su cliente) está al día."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.scripts.export_openapi import OPENAPI_PATH, build_openapi, render_openapi


def test_committed_openapi_matches_the_code() -> None:
    committed = OPENAPI_PATH.read_text(encoding="utf-8")

    assert committed == render_openapi(), (
        "openapi.json está desactualizado: ejecuta `uv run python -m app.scripts.export_openapi`"
    )


def test_authenticated_endpoints_declare_bearer_security_and_error_responses() -> None:
    spec = build_openapi()
    get_me = spec["paths"]["/me"]["get"]

    assert get_me["operationId"] == "get_me"
    assert get_me["security"] == [{"HTTPBearer": []}]
    assert {"401", "404"} <= set(get_me["responses"])
    assert "birth_date" not in spec["components"]["schemas"]["MeResponse"]["properties"]


def test_catalog_endpoints_require_a_session_and_keep_growable_fields_open() -> None:
    spec = build_openapi()
    paths = spec["paths"]

    for path in ("/challenges", "/challenges/highlights", "/challenges/{challenge_id}"):
        assert paths[path]["get"]["security"] == [{"HTTPBearer": []}], path
    # Valores que pueden crecer se publican como string (no enum): un valor nuevo no rompe los
    # tipos generados en apps ya instaladas.
    summary = spec["components"]["schemas"]["ChallengeSummary"]["properties"]
    for field in ("discipline", "difficulty"):
        assert summary[field]["type"] == "string"
        assert "enum" not in summary[field]


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
def test_production_publishes_neither_docs_nor_the_schema(
    test_settings: Settings, path: str
) -> None:
    """Regresión (auditoría M1): `/docs` estaba desactivado, pero `/openapi.json` seguía público."""
    production = create_app(test_settings.model_copy(update={"environment": "production"}))

    with TestClient(production) as client:
        assert client.get(path).status_code == 404


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
def test_other_environments_keep_the_interactive_docs(test_settings: Settings, path: str) -> None:
    with TestClient(create_app(test_settings)) as client:
        assert client.get(path).status_code == 200


def test_participation_endpoints_require_a_session_and_an_idempotency_key() -> None:
    spec = build_openapi()
    paths = spec["paths"]

    for path, method in [
        ("/league/week", "get"),
        ("/participations", "get"),
        ("/participations", "post"),
        ("/participations/{participation_id}", "get"),
        ("/challenges/{challenge_id}/availability", "get"),
    ]:
        assert paths[path][method]["security"] == [{"HTTPBearer": []}], path
    create = paths["/participations"]["post"]
    key = next(p for p in create["parameters"] if p["name"] == "Idempotency-Key")
    assert key["in"] == "header"
    assert key["required"] is True
    # `state` puede crecer (validación en la Fase 4): string, no enum cerrado.
    state = spec["components"]["schemas"]["ParticipationResponse"]["properties"]["state"]
    assert state["type"] == "string"
    assert "enum" not in state


def test_video_and_review_endpoints_are_protected() -> None:
    spec = build_openapi()
    paths = spec["paths"]

    for path, method in [
        ("/attempts/{attempt_id}/video-upload", "post"),
        ("/admin/attempts", "get"),
        ("/admin/attempts/{attempt_id}/validate", "post"),
        ("/admin/attempts/{attempt_id}/reject", "post"),
    ]:
        assert paths[path][method]["security"] == [{"HTTPBearer": []}], path
    assert "403" in paths["/admin/attempts"]["get"]["responses"]
    # El resultado exige el vídeo ya subido.
    result = spec["components"]["schemas"]["AttemptResultCreate"]
    assert set(result["required"]) == {"value", "video"}
    # Nada de rutas de Storage ni claves en el contrato.
    assert "sb_secret" not in str(spec)
