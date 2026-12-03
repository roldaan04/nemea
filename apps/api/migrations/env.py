"""Entorno de Alembic: migraciones online contra PostgreSQL (no se usa el modo offline)."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

# Registran los modelos en Base.metadata (necesario para `--autogenerate`).
import app.modules.challenges.models
import app.modules.economy.models
import app.modules.notifications.models
import app.modules.participations.models
import app.modules.profiles.models
import app.modules.ranking.models
import app.modules.review.models
import app.modules.social.models  # noqa: F401
from app.core.config import DatabaseSettings
from app.core.database import Base

# Importa aquí los modelos de cada módulo nuevo para que `--autogenerate` los vea.

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Los tests inyectan `sqlalchemy.url`; en el resto de casos se usa DATABASE_URL. Migrar solo
# necesita la BD: no se exigen las credenciales de Supabase.
if not config.get_main_option("sqlalchemy.url"):
    config.set_main_option("sqlalchemy.url", DatabaseSettings().database_url)

target_metadata = Base.metadata


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("El modo offline de Alembic no está soportado en NEMEA.")
run_migrations_online()
