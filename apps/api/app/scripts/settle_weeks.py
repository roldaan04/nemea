"""Cierra las semanas de Liga ya cerrables: reparte diamantes y XP de puesto (economy-v2, ADR 0009).

Idempotente: se puede lanzar cada hora o cada día (cron del despliegue) o a mano. Una semana se
cierra a partir del lunes siguiente + 24 h (martes 00:00, hora de Madrid). Las semanas sin
participaciones también se marcan como cerradas.

    uv run python -m app.scripts.settle_weeks
"""

from collections.abc import Callable
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.core.config import DatabaseSettings, get_settings
from app.core.database import create_db_engine, create_session_factory
from app.modules.economy.models import WeekSettlement
from app.modules.economy.settlement import settle_due_weeks


def run(
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    business_timezone: ZoneInfo | None = None,
) -> str:
    """Cierra lo pendiente y devuelve el texto a mostrar (testeable sin capturar stdout)."""
    timezone = business_timezone or ZoneInfo(get_settings().business_timezone)
    engine = create_db_engine(DatabaseSettings().database_url)
    try:
        with create_session_factory(engine)() as session:
            weeks = settle_due_weeks(session, now=now(), business_timezone=timezone)
            if not weeks:
                return "No hay semanas por cerrar."
            lines = []
            for week in weeks:
                settled = session.get(WeekSettlement, week)
                count = settled.participations if settled else 0
                noun = "participación repartida" if count == 1 else "participaciones repartidas"
                lines.append(f"Semana del {week:%d/%m/%Y} cerrada: {count} {noun}.")
            return "\n".join(lines)
    finally:
        engine.dispose()


def main() -> None:
    print(run())  # noqa: T201 - salida de un script de CLI


if __name__ == "__main__":
    main()
