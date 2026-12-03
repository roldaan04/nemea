"""Temporadas (regla R20, decisiones #1 y #12): mes natural en la zona de negocio.

- Lo jugado del día 1 al último día del mes (hora de Madrid) cuenta para esa temporada. Una
  participación pertenece a la temporada del momento en que se crea.
- El día 1 del mes siguiente es **margen para validar**: lo pendiente de la temporada anterior aún
  puede sumar.
- El día 2 a las 00:00 la temporada se **congela**: sus puntos ya no cambian y pasa a ser
  «actual» la temporada del mes en curso.

Función pura y única para todo el sistema, como `league_week`.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

VALIDATION_GRACE_DAYS = 1
_SEASON_ID_LENGTH = 7  # «AAAA-MM»
_DECEMBER = 12


@dataclass(frozen=True, slots=True)
class SeasonWindow:
    """Temporada: `id` «AAAA-MM» y sus límites en UTC."""

    id: str
    starts_at: datetime
    ends_at: datetime
    freezes_at: datetime

    def is_frozen(self, now: datetime) -> bool:
        return now >= self.freezes_at


def season_of(moment: datetime, business_timezone: ZoneInfo) -> SeasonWindow:
    """Temporada a la que pertenece lo que ocurre en `moment` (mes natural en la zona de negocio).

    Raises:
        ValueError: si `moment` no lleva zona horaria.
    """
    if moment.tzinfo is None:
        raise ValueError("season_of necesita un instante con zona horaria")
    local = moment.astimezone(business_timezone)
    return _window(local.year, local.month, business_timezone)


def season_by_id(season_id: str, business_timezone: ZoneInfo) -> SeasonWindow:
    """Raises: ValueError si el id no es «AAAA-MM»."""
    try:
        year, month = (int(part) for part in season_id.split("-"))
        date(year, month, 1)
    except ValueError as exc:
        raise ValueError(f"Temporada no válida: {season_id}") from exc
    if len(season_id) != _SEASON_ID_LENGTH:
        raise ValueError(f"Temporada no válida: {season_id}")
    return _window(year, month, business_timezone)


def current_season(now: datetime, business_timezone: ZoneInfo) -> SeasonWindow:
    """Temporada «actual»: la anterior mientras está en su día de margen; si no, la del mes."""
    this_month = season_of(now, business_timezone)
    previous = season_of(this_month.starts_at - timedelta(microseconds=1), business_timezone)
    return previous if now < previous.freezes_at else this_month


def _window(year: int, month: int, business_timezone: ZoneInfo) -> SeasonWindow:
    next_year, next_month = (year + 1, 1) if month == _DECEMBER else (year, month + 1)
    start = _local_midnight_utc(date(year, month, 1), business_timezone)
    end = _local_midnight_utc(date(next_year, next_month, 1), business_timezone)
    freeze = _local_midnight_utc(
        date(next_year, next_month, 1) + timedelta(days=VALIDATION_GRACE_DAYS), business_timezone
    )
    return SeasonWindow(f"{year:04d}-{month:02d}", start, end, freeze)


def _local_midnight_utc(day: date, business_timezone: ZoneInfo) -> datetime:
    return datetime.combine(day, time(0), tzinfo=business_timezone).astimezone(UTC)
