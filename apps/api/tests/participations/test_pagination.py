"""Cursor de «Mis retos»: ida y vuelta, ligado al filtro y robusto ante manipulación."""

import base64
import json
import uuid
from datetime import UTC, datetime

import pytest

from app.modules.participations.errors import InvalidParticipationCursorError
from app.modules.participations.pagination import (
    ParticipationCursor,
    decode_cursor,
    encode_cursor,
)

VALID_ID = str(uuid.uuid4())


def _raw(payload: object) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()


@pytest.mark.parametrize("state_filter", ["active", "finished", None])
def test_round_trip_keeps_microseconds_and_filter(state_filter: str | None) -> None:
    cursor = ParticipationCursor(
        datetime(2026, 12, 2, 11, 30, 15, 123456, tzinfo=UTC), uuid.uuid4(), state_filter
    )

    assert decode_cursor(encode_cursor(cursor), state_filter=state_filter) == cursor


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("no-es-base64!!", id="not-base64"),
        pytest.param(_raw([1]), id="not-an-object"),
        pytest.param(_raw({"v": 2, "t": 0, "i": VALID_ID, "f": None}), id="other-version"),
        pytest.param(_raw({"v": 1, "t": "0", "i": VALID_ID, "f": None}), id="time-as-string"),
        pytest.param(_raw({"v": 1, "t": True, "i": VALID_ID, "f": None}), id="time-as-bool"),
        pytest.param(_raw({"v": 1, "t": 10**20, "i": VALID_ID, "f": None}), id="time-overflow"),
        pytest.param(_raw({"v": 1, "t": 0, "i": "no-uuid", "f": None}), id="bad-uuid"),
        pytest.param(_raw({"v": 1, "t": 0, "i": 7, "f": None}), id="id-not-string"),
        pytest.param(_raw({"v": 1, "t": 0, "i": VALID_ID, "f": "todo"}), id="unknown-filter"),
        pytest.param("A" * 201, id="too-long"),
    ],
)
def test_malformed_cursors_are_rejected(token: str) -> None:
    with pytest.raises(InvalidParticipationCursorError):
        decode_cursor(token, state_filter=None)


def test_a_cursor_from_another_filter_is_rejected() -> None:
    token = encode_cursor(
        ParticipationCursor(datetime(2026, 12, 2, tzinfo=UTC), uuid.uuid4(), "active")
    )

    with pytest.raises(InvalidParticipationCursorError):
        decode_cursor(token, state_filter="finished")
