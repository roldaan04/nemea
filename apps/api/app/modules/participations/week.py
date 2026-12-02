"""Semana de Liga (regla R4, decisión #1): de lunes 00:00 a lunes 00:00, hora de Madrid.

Función pura y única para todo el sistema: nadie más calcula semanas. En la BD las fechas van en
UTC; la zona de negocio solo decide dónde caen los cortes. La medianoche siempre existe en
Europe/Madrid (los cambios de hora son a las 2:00 y a las 3:00), así que los dos extremos son
instantes inequívocos, aunque la semana de un cambio de hora dure 167 o 169 horas.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class LeagueWeek:
    """Semana de Liga: fecha del lunes (zona de negocio) y sus límites en UTC."""

    start: date
    starts_at: datetime
    ends_at: datetime


def league_week(now: datetime, business_timezone: ZoneInfo) -> LeagueWeek:
    """Semana de Liga que contiene el instante `now` (con zona horaria).

    Raises:
        ValueError: si `now` no lleva zona horaria (ambigüedad inaceptable en reglas de Liga).
    """
    if now.tzinfo is None:
        raise ValueError("league_week necesita un instante con zona horaria")
    local_day = now.astimezone(business_timezone).date()
    monday = local_day - timedelta(days=local_day.weekday())
    return LeagueWeek(
        start=monday,
        starts_at=_local_midnight_utc(monday, business_timezone),
        ends_at=_local_midnight_utc(monday + timedelta(days=7), business_timezone),
    )


def _local_midnight_utc(day: date, business_timezone: ZoneInfo) -> datetime:
    return datetime.combine(day, time(0), tzinfo=business_timezone).astimezone(UTC)
