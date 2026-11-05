"""El contrato OpenAPI versionado (del que el móvil genera su cliente) está al día."""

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
