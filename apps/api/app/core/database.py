"""Acceso a PostgreSQL con SQLAlchemy 2 (síncrono; ver ADR 0001).

- `Base` declara una convención de nombres para constraints: Alembic genera migraciones
  reversibles y con nombres estables (necesario para poder hacer `drop_constraint`).
- El engine y la fábrica de sesiones viven en `app.state` (creados en `create_app`), lo que
  permite a los tests inyectar los suyos.
"""

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, MetaData, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base declarativa de todos los modelos (fechas siempre en UTC: `DateTime(timezone=True)`)."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def create_db_engine(database_url: str) -> Engine:
    # pool_pre_ping evita errores tras reinicios de la BD o conexiones cerradas por el proveedor.
    return create_engine(database_url, pool_pre_ping=True)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db(request: Request) -> Iterator[Session]:
    """Dependencia FastAPI: una sesión por petición, cerrada siempre al terminar.

    Los servicios controlan la transacción (`session.commit()` / `rollback()`); aquí no se hace
    commit: al cerrar la sesión, lo no confirmado se deshace.
    """
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    with session_factory() as session:
        yield session


def ping(session: Session) -> None:
    """Comprueba que la base de datos responde. Lanza la excepción del driver si no."""
    session.execute(text("SELECT 1"))
