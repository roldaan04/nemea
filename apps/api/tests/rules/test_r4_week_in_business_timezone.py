"""Regla R4 + decisión #1: la semana de Liga va de lunes 00:00 a lunes 00:00, hora de Madrid.

Las fechas se guardan en UTC; los cortes caen a medianoche local, también en las semanas de
cambio de hora (marzo y octubre).
"""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.modules.participations.week import league_week
from tests.rules.conftest import Clock, Player

MADRID = ZoneInfo("Europe/Madrid")


@pytest.mark.parametrize(
    ("now_utc", "expected_monday"),
    [
        # Domingo 23:59:59 en Madrid (invierno, UTC+1) sigue siendo la semana anterior.
        (datetime(2026, 12, 6, 22, 59, 59, tzinfo=UTC), date(2026, 11, 30)),
        # Lunes 00:00 en Madrid (domingo 23:00 UTC) ya es la semana nueva.
        (datetime(2026, 12, 6, 23, 0, 0, tzinfo=UTC), date(2026, 12, 7)),
        # Verano (UTC+2): lunes 00:00 en Madrid es domingo 22:00 UTC.
        (datetime(2026, 7, 5, 21, 59, 59, tzinfo=UTC), date(2026, 6, 29)),
        (datetime(2026, 7, 5, 22, 0, 0, tzinfo=UTC), date(2026, 7, 6)),
    ],
)
def test_the_week_starts_on_monday_midnight_in_madrid(
    now_utc: datetime, expected_monday: date
) -> None:
    assert league_week(now_utc, MADRID).start == expected_monday


def test_the_spring_dst_week_lasts_167_hours() -> None:
    # 29 de marzo de 2026: a las 2:00 pasan a ser las 3:00 (semana del 23 de marzo).
    week = league_week(datetime(2026, 3, 25, 12, tzinfo=UTC), MADRID)

    assert week.start == date(2026, 3, 23)
    assert week.starts_at == datetime(2026, 3, 22, 23, tzinfo=UTC)
    assert week.ends_at == datetime(2026, 3, 29, 22, tzinfo=UTC)
    assert week.ends_at - week.starts_at == timedelta(hours=167)


def test_the_autumn_dst_week_lasts_169_hours() -> None:
    # 25 de octubre de 2026: a las 3:00 vuelven a ser las 2:00 (semana del 19 de octubre).
    week = league_week(datetime(2026, 10, 21, 12, tzinfo=UTC), MADRID)

    assert week.starts_at == datetime(2026, 10, 18, 22, tzinfo=UTC)
    assert week.ends_at == datetime(2026, 10, 25, 23, tzinfo=UTC)
    assert week.ends_at - week.starts_at == timedelta(hours=169)


def test_consecutive_weeks_have_no_gaps() -> None:
    week = league_week(datetime(2026, 10, 21, 12, tzinfo=UTC), MADRID)

    assert league_week(week.ends_at, MADRID).starts_at == week.ends_at


def test_naive_datetimes_are_rejected() -> None:
    with pytest.raises(ValueError, match="zona horaria"):
        league_week(datetime(2026, 12, 2, 12), MADRID)  # noqa: DTZ001 - es lo que se prueba


def test_the_api_reports_the_week_and_its_reset_in_utc(
    client: TestClient, player: Player, clock: Clock
) -> None:
    clock.now = datetime(2026, 12, 6, 22, 30, tzinfo=UTC)  # domingo 23:30 en Madrid

    week = client.get("/league/week", headers=player.headers).json()

    assert week["week_start"] == "2026-11-30"
    assert week["resets_at"] == "2026-12-06T23:00:00Z"
