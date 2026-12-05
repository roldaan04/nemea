"""Fixtures de tests con PostgreSQL aislado y Supabase Auth simulado.

- Base de datos dedicada (`nemea_test`, ver infra/postgres/init). Por seguridad, los tests se
  niegan a correr contra una BD cuyo nombre no termine en `_test`.
- Migraciones aplicadas una vez por sesión con Alembic (la misma ruta que en producción).
- Cada test corre dentro de una transacción que se deshace al terminar: no deja rastro.
- Auth: claves de firma generadas localmente y API de administración falsa (sin red).
"""

import os
import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, make_url, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.auth import JwksCache, TokenVerifier
from app.core.config import Settings
from app.core.database import create_db_engine, create_session_factory, get_db
from app.main import create_app
from tests.auth_support import (
    TEST_AUDIENCE,
    TEST_ISSUER,
    TEST_SUPABASE_URL,
    AuthHeaders,
    FakeJwks,
    FakeSupabaseAdmin,
    SigningKey,
    make_token,
    new_ec_key,
    new_rsa_key,
)
from tests.db_support import alembic_config
from tests.storage_support import FakeSupabaseStorage

DEFAULT_TEST_DATABASE_URL = "postgresql+psycopg://nemea:nemea@localhost:5433/nemea_test"


def _test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
    database = make_url(url).database or ""
    if not database.endswith("_test"):
        raise RuntimeError(
            f"TEST_DATABASE_URL apunta a '{database}': los tests solo usan BDs *_test."
        )
    return url


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    return Settings(
        environment="test",
        push_notifications_enabled=False,
        database_url=_test_database_url(),
        log_level="WARNING",
        log_json=True,
        supabase_url=TEST_SUPABASE_URL,
        supabase_secret_key=SecretStr("sb_secret_test_only"),
        _env_file=None,  # ignora apps/api/.env en tests
    )


@pytest.fixture(scope="session")
def engine(test_settings: Settings) -> Iterator[Engine]:
    command.upgrade(alembic_config(test_settings.database_url), "head")
    engine = create_db_engine(test_settings.database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Iterator[Session]:
    """Sesión dentro de una transacción externa que se deshace siempre al acabar el test.

    `create_savepoint` hace que los `commit()` del código bajo prueba sean SAVEPOINTs, de modo
    que tampoco persisten.
    """
    connection = engine.connect()
    transaction = connection.begin()
    # Como en producción (`create_session_factory`): los objetos no caducan al confirmar.
    session = Session(
        bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def committed_sessions(engine: Engine) -> Iterator[sessionmaker[Session]]:
    """Sesiones con commits REALES (tests de concurrencia). Limpia las tablas al terminar."""
    yield create_session_factory(engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE admin_audit_log, notification_preferences, activity_events, push_tokens, "
                "group_members, groups, "
                "friend_invites, user_blocks, friendships, "
                "celebrations, user_achievements, personal_records, "
                "participation_rewards, wallets, week_settlements, ledger_entries, "
                "season_standings, "
                "participation_scores, seasons, "
                "participations, staff_members, profiles, account_deletions, challenges CASCADE"
            )
        )


@pytest.fixture(scope="session")
def ec_key() -> SigningKey:
    return new_ec_key()


@pytest.fixture(scope="session")
def rsa_key() -> SigningKey:
    return new_rsa_key()


@pytest.fixture
def fake_jwks(ec_key: SigningKey, rsa_key: SigningKey) -> FakeJwks:
    return FakeJwks(keys=[ec_key, rsa_key])


@pytest.fixture
def fake_admin() -> FakeSupabaseAdmin:
    return FakeSupabaseAdmin()


@pytest.fixture
def fake_storage() -> FakeSupabaseStorage:
    return FakeSupabaseStorage()


@pytest.fixture
def app(
    test_settings: Settings,
    db_session: Session,
    fake_jwks: FakeJwks,
    fake_admin: FakeSupabaseAdmin,
    fake_storage: FakeSupabaseStorage,
) -> FastAPI:
    verifier = TokenVerifier(
        JwksCache(fake_jwks, ttl_seconds=600), issuer=TEST_ISSUER, audience=TEST_AUDIENCE
    )
    application = create_app(
        test_settings,
        token_verifier=verifier,
        supabase_admin=fake_admin,
        supabase_storage=fake_storage,
    )
    application.dependency_overrides[get_db] = lambda: db_session
    return application


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(ec_key: SigningKey) -> AuthHeaders:
    """Cabeceras `Authorization` con un token válido para el usuario indicado."""

    def build(user_id: uuid.UUID, *, aal: str = "aal1") -> dict[str, str]:
        return {"Authorization": f"Bearer {make_token(ec_key, user_id, aal=aal)}"}

    return build
