"""Sincroniza el catálogo de retos (`seed_data.py`) con la base de datos de la API.

Escribe en la BD de `DATABASE_URL`: el PostgreSQL de Docker en desarrollo, NO Supabase. Es
idempotente; ejecútalo tras las migraciones:

    uv run alembic upgrade head
    uv run python -m app.scripts.seed_challenges
"""

from app.core.config import DatabaseSettings
from app.core.database import create_db_engine, create_session_factory
from app.modules.challenges.catalog_sync import sync_catalog
from app.modules.challenges.seed_data import CHALLENGES


def main() -> None:
    engine = create_db_engine(DatabaseSettings().database_url)
    try:
        with create_session_factory(engine)() as session, session.begin():
            report = sync_catalog(session, CHALLENGES)
    finally:
        engine.dispose()
    print(  # noqa: T201 - salida de un script de CLI
        f"Catálogo sincronizado: {report.inserted} nuevos, {report.updated} actualizados, "
        f"{report.unchanged} sin cambios."
    )


if __name__ == "__main__":
    main()
