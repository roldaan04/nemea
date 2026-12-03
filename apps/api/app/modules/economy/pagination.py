"""Cursor opaco de movimientos: keyset por `(created_at, id)` descendente.

Mismo formato que el de «Mis retos» (versionado, validado estrictamente; ADR 0003 §3).
"""

import base64
import binascii
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.modules.economy.errors import InvalidMovementCursorError

_VERSION = 1
_MAX_LENGTH = 200
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_MIN_MICROS = -62_135_596_800_000_000
_MAX_MICROS = 253_402_300_799_999_999


@dataclass(frozen=True, slots=True)
class MovementCursor:
    created_at: datetime
    entry_id: uuid.UUID


def encode_cursor(cursor: MovementCursor) -> str:
    micros = (cursor.created_at - _EPOCH) // timedelta(microseconds=1)
    raw = json.dumps({"v": _VERSION, "t": micros, "i": str(cursor.entry_id)}).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def decode_cursor(token: str) -> MovementCursor:
    """Raises: InvalidMovementCursorError si está mal formado o es de otra versión."""
    if len(token) > _MAX_LENGTH:
        raise InvalidMovementCursorError
    try:
        padded = token + "=" * (-len(token) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise InvalidMovementCursorError from exc
    if not isinstance(payload, dict) or payload.get("v") != _VERSION:
        raise InvalidMovementCursorError
    micros, raw_id = payload.get("t"), payload.get("i")
    if type(micros) is not int or not _MIN_MICROS <= micros <= _MAX_MICROS:
        raise InvalidMovementCursorError
    if not isinstance(raw_id, str):
        raise InvalidMovementCursorError
    try:
        entry_id = uuid.UUID(raw_id)
    except ValueError as exc:
        raise InvalidMovementCursorError from exc
    return MovementCursor(_EPOCH + timedelta(microseconds=micros), entry_id)
