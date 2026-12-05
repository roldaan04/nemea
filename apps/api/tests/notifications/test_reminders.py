"""Recordatorio de Liga del sábado a las 18:00 (decisión #31): a quién, cuándo y una vez."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.modules.notifications import events
from app.modules.notifications.models import ActivityEvent, NotificationPreferences
from app.modules.notifications.reminders import send_league_reminders
from app.scripts import send_reminders
from tests.challenges.factories import add_challenge
from tests.notifications.test_push import _device
from tests.participations.conftest import Clock, Player
from tests.participations.support import add_profile, start

MADRID = ZoneInfo("Europe/Madrid")
SATURDAY_18 = datetime(2026, 12, 5, 17, tzinfo=UTC)  # sábado 5, 18:00 en Madrid


def _reminders(session: Session) -> list[ActivityEvent]:
    return list(
        session.scalars(
            select(ActivityEvent).where(ActivityEvent.kind == events.KIND_LEAGUE_REMINDER)
        )
    )


def test_nothing_before_saturday_at_six(db_session: Session) -> None:
    user = add_profile(db_session)
    _device(db_session, user, 1)

    created = send_league_reminders(
        db_session, now=SATURDAY_18 - timedelta(minutes=1), business_timezone=MADRID
    )

    assert created == 0
    assert _reminders(db_session) == []


def test_reminds_only_players_with_a_device_and_slots_left(
    client: TestClient,
    db_session: Session,
    clock: Clock,
    make_player: Callable[[], Player],
) -> None:
    clock.now = SATURDAY_18 - timedelta(hours=2)
    one_used, all_used, no_device = make_player(), make_player(), make_player()
    _device(db_session, one_used.id, 1)
    _device(db_session, one_used.id, 2)  # dos dispositivos: un solo recordatorio
    _device(db_session, all_used.id, 3)
    start(client, one_used.headers, add_challenge(db_session).id, "league")
    for _ in range(3):
        start(client, all_used.headers, add_challenge(db_session).id, "league")

    created = send_league_reminders(db_session, now=SATURDAY_18, business_timezone=MADRID)

    reminders = _reminders(db_session)
    assert created == 1
    assert [event.user_id for event in reminders] == [one_used.id]
    assert reminders[0].payload == {"week": "2026-11-30", "slots_left": 2}
    assert reminders[0].link == "/challenges?tab=league"
    assert reminders[0].push_status == "pending"
    assert no_device.id not in {event.user_id for event in reminders}


def test_one_reminder_per_week(db_session: Session) -> None:
    user = add_profile(db_session)
    _device(db_session, user, 1)

    first = send_league_reminders(db_session, now=SATURDAY_18, business_timezone=MADRID)
    sunday = send_league_reminders(
        db_session, now=SATURDAY_18 + timedelta(hours=20), business_timezone=MADRID
    )
    next_week = send_league_reminders(
        db_session, now=SATURDAY_18 + timedelta(days=7), business_timezone=MADRID
    )

    assert (first, sunday, next_week) == (1, 0, 1)
    assert [event.payload["slots_left"] for event in _reminders(db_session)] == [3, 3]


def test_a_muted_reminder_stays_in_the_feed_without_push(db_session: Session) -> None:
    user = add_profile(db_session)
    _device(db_session, user, 1)
    db_session.add(NotificationPreferences(user_id=user, reminders=False, updated_at=SATURDAY_18))
    db_session.flush()

    send_league_reminders(db_session, now=SATURDAY_18, business_timezone=MADRID)

    assert [event.push_status for event in _reminders(db_session)] == ["skipped"]


def test_cli_creates_the_reminders_once(
    committed_sessions: sessionmaker[Session],
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(send_reminders, "get_settings", lambda: test_settings)
    with committed_sessions() as session:
        user = add_profile(session)
        _device(session, user, 1)
        session.commit()

    assert send_reminders.run(lambda: SATURDAY_18) == "Recordatorios de Liga creados: 1."
    assert send_reminders.run(lambda: SATURDAY_18) == "Recordatorios de Liga creados: 0."
