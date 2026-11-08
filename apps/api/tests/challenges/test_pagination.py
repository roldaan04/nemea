"""Cursor opaco del catálogo: ida y vuelta, ligado al filtro y robusto ante manipulación."""

import base64
import json
import uuid

import pytest

from app.modules.challenges.errors import InvalidCursorError
from app.modules.challenges.pagination import CatalogCursor, decode_cursor, encode_cursor


def _raw(payload: object) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()


@pytest.mark.parametrize("league_eligible", [True, False, None])
def test_cursor_round_trips_with_the_same_filter(league_eligible: bool | None) -> None:
    cursor = CatalogCursor(30, uuid.uuid4(), league_eligible)

    assert decode_cursor(encode_cursor(cursor), league_eligible=league_eligible) == cursor


@pytest.mark.parametrize(
    ("created_with", "used_with"),
    [(True, False), (True, None), (False, True), (False, None), (None, True), (None, False)],
)
def test_cursor_created_with_another_filter_is_rejected(
    created_with: bool | None, used_with: bool | None
) -> None:
    token = encode_cursor(CatalogCursor(10, uuid.uuid4(), created_with))

    with pytest.raises(InvalidCursorError):
        decode_cursor(token, league_eligible=used_with)


VALID_ID = str(uuid.uuid4())


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("no-es-base64!!", id="not-base64"),
        pytest.param(base64.urlsafe_b64encode(b"\xff\xfe").decode(), id="not-utf8"),
        pytest.param(_raw("texto"), id="not-an-object"),
        pytest.param(_raw([1, 2]), id="list"),
        pytest.param(_raw({"v": 2, "s": 1, "i": VALID_ID, "l": None}), id="other-version"),
        pytest.param(_raw({"v": 1, "s": "1", "i": VALID_ID, "l": None}), id="sort-as-string"),
        pytest.param(_raw({"v": 1, "s": True, "i": VALID_ID, "l": None}), id="sort-as-bool"),
        pytest.param(_raw({"v": 1, "s": 1, "i": "no-uuid", "l": None}), id="bad-uuid"),
        pytest.param(_raw({"v": 1, "s": 1, "i": 7, "l": None}), id="id-not-string"),
        pytest.param(_raw({"v": 1, "s": 1, "i": VALID_ID}), id="missing-filter-means-none"),
        pytest.param("A" * 201, id="too-long"),
    ],
)
def test_malformed_cursors_are_rejected(token: str) -> None:
    with pytest.raises(InvalidCursorError):
        # Se decodifica como si el filtro fuera `True`: el caso «sin l» (None) tampoco vale.
        decode_cursor(token, league_eligible=True)


@pytest.mark.parametrize("fake_bool", [1, 0])
def test_integers_are_not_accepted_as_filter_booleans(fake_bool: int) -> None:
    token = _raw({"v": 1, "s": 1, "i": VALID_ID, "l": fake_bool})

    with pytest.raises(InvalidCursorError):
        decode_cursor(token, league_eligible=bool(fake_bool))


@pytest.mark.parametrize("sort_order", [2**31, -(2**31) - 1, 10**30])
def test_sort_order_outside_the_column_range_is_rejected(sort_order: int) -> None:
    """Regresión (auditoría I3): llegaba a PostgreSQL y respondía 500 (integer out of range)."""
    token = _raw({"v": 1, "s": sort_order, "i": VALID_ID, "l": None})

    with pytest.raises(InvalidCursorError):
        decode_cursor(token, league_eligible=None)


@pytest.mark.parametrize("sort_order", [2**31 - 1, -(2**31)])
def test_sort_order_at_the_column_limits_is_accepted(sort_order: int) -> None:
    token = _raw({"v": 1, "s": sort_order, "i": VALID_ID, "l": None})

    assert decode_cursor(token, league_eligible=None).sort_order == sort_order
