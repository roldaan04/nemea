"""Fixtures de tests con PostgreSQL aislado.

- Base de datos dedicada (`nemea_test`, ver infra/postgres/init). Por seguridad, los tests se
  niegan a correr contra una BD cuyo nombre no termine en `_test`.
- Migraciones aplicadas una vez por sesión con Alembic (la misma ruta que en producción).
- Cada test corre dentro de una transacción que se deshace al terminar: no deja rastro.
"""

import os
from collections.abc import Iterator

import pytest
from alembic import command
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, make_url
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import create_db_engine, get_db
from app.main import create_app
from tests.db_support import alembic_config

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
        database_url=_test_database_url(),
        log_level="WARNING",
        log_json=True,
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
    que tampoco persisten. (Los tests de concurrencia de la Fase 3 necesitarán commits reales y
    una fixture propia que limpie tablas.)
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def app(test_settings: Settings, db_session: Session) -> FastAPI:
    application = create_app(test_settings)
    application.dependency_overrides[get_db] = lambda: db_session
    return application


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
