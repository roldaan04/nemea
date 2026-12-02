"""Cursor opaco de «Mis retos»: keyset por `(created_at, id)` descendente, ligado al filtro.

Mismo diseño que el cursor del catálogo (ADR 0003 §3): versionado, validado estrictamente y
ligado al filtro `state` con el que se creó. Reutilizarlo con otro filtro es `invalid_cursor`.
El instante va en microsegundos desde la época UTC (entero exacto, sin pérdidas de float).
"""

import base64
import binascii
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.modules.participations.errors import InvalidParticipationCursorError

_VERSION = 1
_MAX_LENGTH = 200
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_FILTERS = ("active", "finished", None)
# Rango representable por `datetime` (años 1–9999), en microsegundos desde la época.
_MIN_MICROS = -62_135_596_800_000_000
_MAX_MICROS = 253_402_300_799_999_999


@dataclass(frozen=True, slots=True)
class ParticipationCursor:
    created_at: datetime
    participation_id: uuid.UUID
    state_filter: str | None


def encode_cursor(cursor: ParticipationCursor) -> str:
    micros = (cursor.created_at - _EPOCH) // timedelta(microseconds=1)
    payload = {
        "v": _VERSION,
        "t": micros,
        "i": str(cursor.participation_id),
        "f": cursor.state_filter,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def decode_cursor(token: str, *, state_filter: str | None) -> ParticipationCursor:
    """Decodifica un cursor para la consulta actual.

    Raises:
        InvalidParticipationCursorError: mal formado, de otra versión o de otro filtro.
    """
    if len(token) > _MAX_LENGTH:
        raise InvalidParticipationCursorError
    try:
        padded = token + "=" * (-len(token) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise InvalidParticipationCursorError from exc
    if not isinstance(payload, dict) or payload.get("v") != _VERSION:
        raise InvalidParticipationCursorError
    micros, raw_id, cursor_filter = payload.get("t"), payload.get("i"), payload.get("f")
    if type(micros) is not int or not _MIN_MICROS <= micros <= _MAX_MICROS:
        raise InvalidParticipationCursorError
    if not isinstance(raw_id, str) or cursor_filter not in _FILTERS:
        raise InvalidParticipationCursorError
    if cursor_filter != state_filter:
        raise InvalidParticipationCursorError
    try:
        participation_id = uuid.UUID(raw_id)
    except ValueError as exc:
        raise InvalidParticipationCursorError from exc
    return ParticipationCursor(
        _EPOCH + timedelta(microseconds=micros), participation_id, cursor_filter
    )
