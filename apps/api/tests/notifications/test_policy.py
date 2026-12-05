"""Horas de silencio y hora del recordatorio de Liga (decisión #31): funciones puras."""

from datetime import UTC, datetime

import pytest

from app.modules.notifications.policy import (
    CATEGORIES,
    KIND_CATEGORY,
    category_of,
    quiet_push_after,
    reminder_due,
)

# Diciembre: Madrid = UTC+1.
NINE_MADRID_THURSDAY = datetime(2026, 12, 3, 8, tzinfo=UTC)


@pytest.mark.parametrize(
    ("utc", "expected"),
    [
        (datetime(2026, 12, 2, 20, 59, tzinfo=UTC), None),  # 21:59 Madrid
        (datetime(2026, 12, 2, 21, 0, tzinfo=UTC), NINE_MADRID_THURSDAY),  # 22:00
        (datetime(2026, 12, 2, 23, 30, tzinfo=UTC), NINE_MADRID_THURSDAY),  # 00:30 del jueves
        (datetime(2026, 12, 3, 7, 59, tzinfo=UTC), NINE_MADRID_THURSDAY),  # 08:59
        (datetime(2026, 12, 3, 8, 0, tzinfo=UTC), None),  # 09:00
    ],
)
def test_quiet_hours_run_from_22_to_9_madrid(utc: datetime, expected: datetime | None) -> None:
    assert quiet_push_after(utc) == expected


def test_quiet_hours_follow_summer_time() -> None:
    # Julio: Madrid = UTC+2. 23:00 Madrid → 9:00 Madrid del día siguiente (07:00 UTC).
    assert quiet_push_after(datetime(2027, 7, 1, 21, tzinfo=UTC)) == datetime(
        2027, 7, 2, 7, tzinfo=UTC
    )


@pytest.mark.parametrize(
    ("utc", "due"),
    [
        (datetime(2026, 12, 2, 11, tzinfo=UTC), False),  # miércoles
        (datetime(2026, 12, 5, 16, 59, tzinfo=UTC), False),  # sábado 17:59 Madrid
        (datetime(2026, 12, 5, 17, 0, tzinfo=UTC), True),  # sábado 18:00
        (datetime(2026, 12, 6, 22, 59, tzinfo=UTC), True),  # domingo 23:59
        (datetime(2026, 12, 6, 23, 0, tzinfo=UTC), False),  # lunes 00:00: semana nueva
    ],
)
def test_the_league_reminder_is_due_from_saturday_18_madrid(utc: datetime, due: bool) -> None:
    assert reminder_due(utc) is due


def test_every_kind_belongs_to_a_known_category() -> None:
    assert set(KIND_CATEGORY.values()) <= set(CATEGORIES)
    assert category_of("league_reminder") == "reminders"
    assert category_of("unknown_kind") is None
