"""Cierra las temporadas ya congeladas y guarda su clasificación final (Fase 5, R20).

Idempotente: se puede lanzar a diario (p. ej. desde un cron el día 2 de cada mes) o a mano. Una
temporada solo se cierra a partir del día 2 a las 00:00 (hora de Madrid) del mes siguiente.

    uv run python -m app.scripts.close_seasons
"""

from collections.abc import Callable
from datetime import UTC, datetime

from app.core.config import DatabaseSettings
from app.core.database import create_db_engine, create_session_factory
from app.modules.ranking.service import closable_seasons, close_season


def run(now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> str:
    """Cierra lo pendiente y devuelve el texto a mostrar (testeable sin capturar stdout)."""
    engine = create_db_engine(DatabaseSettings().database_url)
    try:
        with create_session_factory(engine)() as session:
            moment = now()
            pending = closable_seasons(session, now=moment)
            if not pending:
                return "No hay temporadas por cerrar."
            lines = []
            for season_id in pending:
                players = close_season(session, season_id, now=moment)
                noun = "jugador clasificado" if players == 1 else "jugadores clasificados"
                lines.append(f"Temporada {season_id} cerrada: {players} {noun}.")
            return "\n".join(lines)
    finally:
        engine.dispose()


def main() -> None:
    print(run())  # noqa: T201 - salida de un script de CLI


if __name__ == "__main__":
    main()
