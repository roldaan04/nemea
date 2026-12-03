"""Envío de push: cola outbox, lotes, tokens dados de baja y reintentos (ADR 0008)."""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.modules.notifications import events
from app.modules.notifications.models import ActivityEvent, PushToken
from app.modules.notifications.push import (
    EXPO_BATCH_SIZE,
    MAX_PUSH_ATTEMPTS,
    ExpoPushClient,
    PushMessage,
    PushTicket,
    PushUnavailableError,
    deliver_pending,
)
from app.scripts import send_notifications
from tests.participations.support import WEDNESDAY, add_profile


@dataclass
class FakePush:
    """Cliente falso: registra lotes y responde según `errors` (token → error) o `down`."""

    errors: dict[str, str] = field(default_factory=dict)
    down: bool = False
    batches: list[list[PushMessage]] = field(default_factory=list)

    def send(self, messages: list[PushMessage]) -> list[PushTicket]:
        if self.down:
            raise PushUnavailableError
        self.batches.append(messages)
        return [
            PushTicket(ok=m.token not in self.errors, error=self.errors.get(m.token))
            for m in messages
        ]


def _token(index: int) -> str:
    return f"ExponentPushToken[device{index:014d}]"


def _device(session: Session, user_id: uuid.UUID, index: int) -> str:
    token = _token(index)
    session.add(
        PushToken(
            token=token,
            user_id=user_id,
            platform="ios",
            created_at=WEDNESDAY,
            last_seen_at=WEDNESDAY,
        )
    )
    session.flush()
    return token


def _event(session: Session, user_id: uuid.UUID, *, at: datetime = WEDNESDAY) -> ActivityEvent:
    event = events.notify(session, user_id, events.friend_request("ana"), actor_id=None, now=at)
    assert event is not None
    session.flush()
    return event


def test_sends_one_message_per_device_and_marks_sent(db_session: Session) -> None:
    user = add_profile(db_session)
    tokens = {_device(db_session, user, 1), _device(db_session, user, 2)}
    event = _event(db_session, user)
    push = FakePush()

    report = deliver_pending(db_session, push, now=WEDNESDAY + timedelta(seconds=5))

    assert report.sent == 1
    assert {m.token for m in push.batches[0]} == tokens
    assert push.batches[0][0].data == {
        "url": event.link,
        "event_id": str(event.id),
        "kind": "friend_request",
    }
    assert event.push_status == "sent"
    assert deliver_pending(db_session, push, now=WEDNESDAY).sent == 0  # nada pendiente


def test_without_devices_or_too_old_it_is_skipped(db_session: Session) -> None:
    no_device = _event(db_session, add_profile(db_session))
    user = add_profile(db_session)
    _device(db_session, user, 1)
    stale = _event(db_session, user, at=WEDNESDAY - timedelta(hours=2))
    push = FakePush()

    report = deliver_pending(db_session, push, now=WEDNESDAY)

    assert report.skipped == 2
    assert (no_device.push_status, stale.push_status) == ("skipped", "skipped")
    assert push.batches == []


def test_device_not_registered_deletes_the_token(db_session: Session) -> None:
    user = add_profile(db_session)
    dead, alive = _device(db_session, user, 1), _device(db_session, user, 2)
    event = _event(db_session, user)

    deliver_pending(db_session, FakePush(errors={dead: "DeviceNotRegistered"}), now=WEDNESDAY)

    assert event.push_status == "sent"  # le llegó al otro dispositivo
    assert db_session.get(PushToken, dead) is None
    assert db_session.get(PushToken, alive) is not None


def test_unavailable_service_retries_then_fails(db_session: Session) -> None:
    user = add_profile(db_session)
    _device(db_session, user, 1)
    event = _event(db_session, user)
    push = FakePush(down=True)

    for attempt in range(1, MAX_PUSH_ATTEMPTS):
        deliver_pending(db_session, push, now=WEDNESDAY)
        assert (event.push_status, event.push_attempts) == ("pending", attempt)
    report = deliver_pending(db_session, push, now=WEDNESDAY)
    assert report.failed == 1
    assert event.push_status == "failed"


def test_messages_are_batched_by_expo_limit(db_session: Session) -> None:
    user = add_profile(db_session)
    for index in range(EXPO_BATCH_SIZE + 5):
        _device(db_session, user, index)
    _event(db_session, user)
    push = FakePush()

    deliver_pending(db_session, push, now=WEDNESDAY)

    assert [len(batch) for batch in push.batches] == [EXPO_BATCH_SIZE, 5]


def test_expo_client_parses_tickets_and_sends_bearer() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen["auth"] = request.headers.get("Authorization")
        seen["body"] = json.loads(request.content)
        return httpx2.Response(
            200,
            json={
                "data": [
                    {"status": "ok", "id": "x"},
                    {
                        "status": "error",
                        "message": "gone",
                        "details": {"error": "DeviceNotRegistered"},
                    },
                ]
            },
        )

    client = ExpoPushClient(SecretStr("expo-token"), transport=httpx2.MockTransport(handler))
    messages = [PushMessage(_token(i), "T", "B", {"url": "/x"}) for i in range(2)]

    tickets = client.send(messages)

    assert tickets == [PushTicket(ok=True), PushTicket(ok=False, error="DeviceNotRegistered")]
    assert seen["auth"] == "Bearer expo-token"
    assert isinstance(seen["body"], list)
    assert seen["body"][0]["to"] == _token(0)


@pytest.mark.parametrize(
    "response",
    [httpx2.Response(500), httpx2.Response(200, json={"data": []}), httpx2.Response(200, text="?")],
)
def test_expo_client_raises_on_bad_responses(response: httpx2.Response) -> None:
    client = ExpoPushClient(transport=httpx2.MockTransport(lambda _request: response))
    with pytest.raises(PushUnavailableError):
        client.send([PushMessage(_token(1), "T", "B", {})])


def test_cli_sends_pending_notices(
    committed_sessions: sessionmaker[Session],
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(send_notifications, "get_settings", lambda: test_settings)
    assert send_notifications.run(lambda: WEDNESDAY).startswith("Push desactivado")
    with committed_sessions() as session:
        user = add_profile(session)
        _device(session, user, 1)
        _event(session, user)
        session.commit()
    push = FakePush()

    output = send_notifications.run(lambda: WEDNESDAY, client=push)

    assert output.startswith("Enviados: 1 ")
    assert len(push.batches) == 1
    assert send_notifications.run(lambda: WEDNESDAY, client=push).startswith("Enviados: 0 ")
