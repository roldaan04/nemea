"""Infraestructura de BD: aislamiento de los tests y migraciones reversibles."""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, inspect, text
from sqlalchemy.orm import Session

import app.modules.challenges.models
import app.modules.economy.models
import app.modules.notifications.models
import app.modules.participations.models
import app.modules.profiles.models
import app.modules.ranking.models
import app.modules.review.models
import app.modules.social.models  # noqa: F401
from app.core.config import Settings
from app.core.database import Base
from tests.db_support import alembic_config


def test_writes_inside_a_test_are_invisible_outside_its_transaction(
    db_session: Session, engine: Engine
) -> None:
    db_session.execute(text("CREATE TABLE isolation_probe (id int)"))
    db_session.execute(text("INSERT INTO isolation_probe VALUES (1)"))
    db_session.commit()  # con create_savepoint esto es un SAVEPOINT, no un commit real

    with engine.connect() as other_connection:
        assert not inspect(other_connection).has_table("isolation_probe")


def test_migrations_upgrade_and_downgrade_cleanly(test_settings: Settings, engine: Engine) -> None:
    config = alembic_config(test_settings.database_url)
    head = ScriptDirectory.from_config(config).get_current_head()

    command.downgrade(config, "base")
    command.upgrade(config, "head")

    with engine.connect() as connection:
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert version == head


def test_migration_history_is_linear() -> None:
    script = ScriptDirectory.from_config(alembic_config("postgresql+psycopg://unused/x_test"))

    assert len(script.get_heads()) == 1, "Hay varias cabezas: fusiona las migraciones"


def test_models_match_the_migrations(engine: Engine) -> None:
    """Si alguien cambia un modelo sin crear la migración, este test lo detecta."""
    with engine.connect() as connection:
        migration_context = MigrationContext.configure(
            connection, opts={"compare_type": True, "compare_server_default": True}
        )
        differences = compare_metadata(migration_context, Base.metadata)

    assert differences == [], f"Modelos y migraciones no coinciden: {differences}"
