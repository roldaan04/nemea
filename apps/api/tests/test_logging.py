import json

import pytest
import structlog
from pydantic import SecretStr

from app.core.config import Settings
from app.core.logging import REDACTED, configure_logging, redact_sensitive

DB_URL = "postgresql+psycopg://user:pass@localhost:5432/nemea_test"


def test_redacts_sensitive_keys_and_keeps_the_rest() -> None:
    event = {
        "event": "login",
        "authorization": "Bearer eyJ...",
        "user_password": "hunter2",
        "SUPABASE_SERVICE_ROLE_KEY": "abc",
        "api_key": "xyz",
        "refresh_token": "r1",
        "email": "ana@example.com",
        "birth_date": "2010-01-01",
        "username": "ana",
        "user_id": "u-42",
    }

    result = redact_sensitive(None, "info", dict(event))

    assert result["authorization"] == REDACTED
    assert result["user_password"] == REDACTED
    assert result["SUPABASE_SERVICE_ROLE_KEY"] == REDACTED
    assert result["api_key"] == REDACTED
    assert result["refresh_token"] == REDACTED
    assert result["email"] == REDACTED
    assert result["birth_date"] == REDACTED
    assert result["username"] == REDACTED
    assert result["user_id"] == "u-42"
    assert result["event"] == "login"


def test_json_tracebacks_never_include_frame_locals(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(
        Settings(
            database_url=DB_URL,
            supabase_url="https://abc.supabase.co",
            supabase_secret_key=SecretStr("sb_secret_x"),
            log_json=True,
            _env_file=None,
        ),
    )
    authorization = "Bearer super-secret-token"  # variable local que no debe filtrarse

    try:
        raise RuntimeError("boom")
    except RuntimeError:
        structlog.get_logger("test").exception("failed", path="/x")

    output = capsys.readouterr().err
    record = json.loads(output.strip().splitlines()[-1])
    assert record["exception"][0]["exc_type"] == "RuntimeError"
    assert "locals" not in record["exception"][0]["frames"][0]
    assert authorization not in output
