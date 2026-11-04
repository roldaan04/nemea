import pytest
from pydantic import ValidationError

from app.core.config import Settings

VALID_URL = "postgresql+psycopg://user:pass@localhost:5432/nemea"


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {"database_url": VALID_URL, "_env_file": None} | overrides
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


def test_requires_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)
