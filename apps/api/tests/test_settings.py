import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import ConfigurationError, Settings, load_settings

VALID_URL = "postgresql+psycopg://user:pass@localhost:5432/nemea"
REQUIRED = {
    "database_url": VALID_URL,
    "supabase_url": "https://abc.supabase.co",
    "supabase_secret_key": "sb_secret_x",
}


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = REQUIRED | {"_env_file": None} | overrides
    return Settings(**values)  # type: ignore[arg-type]


def test_cors_origins_accepts_comma_separated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:8081, https://admin.example.com")

    settings = make_settings()

    assert settings.cors_origins == ["http://localhost:8081", "https://admin.example.com"]


def test_rejects_database_url_without_psycopg_driver() -> None:
    with pytest.raises(ValidationError, match="psycopg"):
        make_settings(database_url="postgresql://user:pass@localhost/nemea")


def test_rejects_unknown_business_timezone() -> None:
    with pytest.raises(ValidationError, match="Zona horaria"):
        make_settings(business_timezone="Mars/Olympus")


@pytest.mark.parametrize(
    ("environment", "log_json", "expected"),
    [("local", None, False), ("production", None, True), ("local", True, True)],
)
def test_json_logs_default_depends_on_environment(
    environment: str, log_json: bool | None, expected: bool
) -> None:
    settings = make_settings(environment=environment, log_json=log_json)

    assert settings.use_json_logs is expected


def test_missing_required_variables_fail_with_clear_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for variable in ("DATABASE_URL", "SUPABASE_URL", "SUPABASE_SECRET_KEY"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.chdir(os.path.dirname(__file__))  # sin apps/api/.env a la vista

    with pytest.raises(ConfigurationError) as error:
        load_settings()

    message = str(error.value)
    assert "DATABASE_URL: falta (obligatoria)" in message
    assert "SUPABASE_URL: falta (obligatoria)" in message
    assert "SUPABASE_SECRET_KEY: falta (obligatoria)" in message
    assert ".env.example" in message


def test_rejects_legacy_or_publishable_key_as_secret() -> None:
    with pytest.raises(ValidationError, match="sb_secret_"):
        make_settings(supabase_secret_key="sb_publishable_abc")


def test_rejects_non_https_supabase_url() -> None:
    with pytest.raises(ValidationError, match="https"):
        make_settings(supabase_url="http://abc.supabase.co")


def test_derives_issuer_and_jwks_url_from_supabase_url() -> None:
    settings = make_settings(supabase_url="https://abc.supabase.co/")

    assert settings.supabase_issuer == "https://abc.supabase.co/auth/v1"
    assert settings.supabase_jwks_url == "https://abc.supabase.co/auth/v1/.well-known/jwks.json"


def test_secret_key_is_masked_in_repr() -> None:
    settings = make_settings(supabase_secret_key="sb_secret_very_private")

    assert "sb_secret_very_private" not in repr(settings)


def test_empty_variables_fall_back_to_defaults(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Regresión: `LOG_JSON=` vacío (tal cual en .env.example) impedía arrancar la API."""
    env_file = tmp_path / ".env"
    env_file.write_text("LOG_JSON=\nLOG_LEVEL=\n", encoding="utf-8")
    monkeypatch.setenv("CORS_ORIGINS", "")

    settings = make_settings(_env_file=env_file)

    assert settings.log_json is None
    assert settings.log_level == "INFO"
    assert settings.cors_origins == []


def test_env_example_loads_as_is(tmp_path: Path) -> None:
    """Copiar .env.example y rellenar solo lo obligatorio debe bastar para arrancar."""
    example = (Path(__file__).resolve().parents[1] / ".env.example").read_text(encoding="utf-8")
    env_file = tmp_path / ".env"
    env_file.write_text(example, encoding="utf-8")

    settings = make_settings(_env_file=env_file)

    assert settings.log_json is None
