"""Utilidades de BD compartidas por fixtures y tests."""

import os

from alembic.config import Config

API_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def alembic_config(database_url: str) -> Config:
    """Configuración de Alembic apuntando a `database_url` (no usa DATABASE_URL del entorno)."""
    config = Config(os.path.join(API_ROOT, "alembic.ini"))
    config.set_main_option("script_location", os.path.join(API_ROOT, "migrations"))
    config.set_main_option("sqlalchemy.url", database_url)
    return config
