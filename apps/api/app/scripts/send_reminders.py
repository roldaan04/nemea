"""Recordatorio de Liga del sábado: avisa a quien aún tiene huecos esta semana (decisión #31).

Idempotente: antes del sábado a las 18:00 (Madrid) no hace nada, y nunca crea dos recordatorios
para la misma persona y semana. Prográmalo cada hora (o el sábado a las 18:00) junto a
`send_notifications`, que es quien los envía por push.

    uv run python -m app.scripts.send_reminders
"""

from collections.abc import Callable
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.core.config import get_settings
from app.core.database import create_db_engine, create_session_factory
from app.modules.notifications.reminders import send_league_reminders


def run(now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> str:
    """Crea los recordatorios que tocan y devuelve el texto a mostrar."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    try:
        with create_session_factory(engine)() as session:
            created = send_league_reminders(
                session, now=now(), business_timezone=ZoneInfo(settings.business_timezone)
            )
    finally:
        engine.dispose()
    return f"Recordatorios de Liga creados: {created}."


def main() -> None:
    print(run())  # noqa: T201 - salida de un script de CLI


if __name__ == "__main__":
    main()
