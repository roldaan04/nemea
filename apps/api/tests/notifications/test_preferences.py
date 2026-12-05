"""Preferencias de avisos por categoría y horas de silencio (decisión #31)."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.notifications import events
from app.modules.notifications.models import NotificationPreferences
from app.modules.notifications.push import PUSH_MAX_AGE, deliver_pending
from tests.auth_support import AuthHeaders
from tests.notifications.test_push import FakePush, _device
from tests.participations.conftest import Player
from tests.participations.support import WEDNESDAY, add_profile

ALL_ON = {
    "social": True,
    "validations": True,
    "reminders": True,
    "ranking": True,
    "achievements": True,
    "quiet_hours": True,
}
NIGHT = datetime(2026, 12, 2, 22, 30, tzinfo=UTC)  # 23:30 en Madrid
NINE_MADRID = datetime(2026, 12, 3, 8, tzinfo=UTC)


def _prefs(session: Session, user_id: uuid.UUID, **values: bool) -> None:
    session.add(NotificationPreferences(user_id=user_id, updated_at=WEDNESDAY, **values))
    session.flush()


class TestApi:
    def test_everything_is_on_by_default(self, client: TestClient, player: Player) -> None:
        response = client.get("/me/notification-preferences", headers=player.headers)

        assert response.status_code == 200
        assert response.json() == ALL_ON

    def test_saving_replaces_the_preferences(self, client: TestClient, player: Player) -> None:
        body = {**ALL_ON, "social": False, "quiet_hours": False}

        saved = client.put("/me/notification-preferences", json=body, headers=player.headers)
        again = client.put("/me/notification-preferences", json=body, headers=player.headers)

        assert saved.status_code == again.status_code == 200
        assert saved.json() == body
        assert client.get("/me/notification-preferences", headers=player.headers).json() == body

    def test_every_field_is_required(self, client: TestClient, player: Player) -> None:
        response = client.put(
            "/me/notification-preferences", json={"social": False}, headers=player.headers
        )

        assert response.status_code == 422

    def test_needs_a_profile(self, client: TestClient, auth_headers: AuthHeaders) -> None:
        response = client.put(
            "/me/notification-preferences", json=ALL_ON, headers=auth_headers(uuid.uuid4())
        )

        assert response.status_code == 404
        assert response.json()["code"] == "profile_not_found"

    def test_needs_a_session(self, client: TestClient) -> None:
        assert client.get("/me/notification-preferences").status_code == 401
        assert client.put("/me/notification-preferences", json=ALL_ON).status_code == 401


class TestNotify:
    def test_a_muted_category_still_reaches_the_feed_without_push(
        self, db_session: Session
    ) -> None:
        user = add_profile(db_session)
        _prefs(db_session, user, social=False)

        social = events.notify(
            db_session, user, events.friend_request("ana"), actor_id=None, now=WEDNESDAY
        )
        ranking = events.notify(
            db_session, user, events.overtaken("ana", "2026-12", 5), actor_id=None, now=WEDNESDAY
        )

        assert social is not None
        assert social.push_status == "skipped"
        assert ranking is not None
        assert ranking.push_status == "pending"

    def test_quiet_hours_defer_the_push_to_nine(self, db_session: Session) -> None:
        user = add_profile(db_session)

        event = events.notify(
            db_session, user, events.friend_request("ana"), actor_id=None, now=NIGHT
        )

        assert event is not None
        assert event.push_status == "pending"
        assert event.push_after == NINE_MADRID

    def test_quiet_hours_can_be_turned_off(self, db_session: Session) -> None:
        user = add_profile(db_session)
        _prefs(db_session, user, quiet_hours=False)

        event = events.notify(
            db_session, user, events.friend_request("ana"), actor_id=None, now=NIGHT
        )

        assert event is not None
        assert event.push_after is None


class TestDelivery:
    def test_a_deferred_push_waits_until_quiet_hours_end(self, db_session: Session) -> None:
        user = add_profile(db_session)
        _device(db_session, user, 1)
        events.notify(db_session, user, events.friend_request("ana"), actor_id=None, now=NIGHT)
        push = FakePush()

        before = deliver_pending(db_session, push, now=NINE_MADRID - timedelta(minutes=1))
        after = deliver_pending(db_session, push, now=NINE_MADRID + timedelta(minutes=5))

        assert before.sent == 0
        assert after.sent == 1

    def test_the_max_age_counts_from_the_end_of_quiet_hours(self, db_session: Session) -> None:
        user = add_profile(db_session)
        _device(db_session, user, 1)
        event = events.notify(
            db_session, user, events.friend_request("ana"), actor_id=None, now=NIGHT
        )
        assert event is not None

        report = deliver_pending(
            db_session, FakePush(), now=NINE_MADRID + PUSH_MAX_AGE + timedelta(seconds=1)
        )

        assert report.skipped == 1
        assert event.push_status == "skipped"
