"""Cursor opaco de paginación por keyset `(created_at, id)` descendente.

Versionado y validado estrictamente (ADR 0003 §3): un cursor manipulado o de otra versión nunca
llega a la consulta. Cada módulo pasa su propio error de dominio para el mensaje al usuario.
"""

import base64
import binascii
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

_VERSION = 1
MAX_CURSOR_LENGTH = 200
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_MIN_MICROS = -62_135_596_800_000_000
_MAX_MICROS = 253_402_300_799_999_999


@dataclass(frozen=True, slots=True)
class KeysetCursor:
    created_at: datetime
    row_id: uuid.UUID


def encode_keyset(cursor: KeysetCursor) -> str:
    micros = (cursor.created_at - _EPOCH) // timedelta(microseconds=1)
    raw = json.dumps({"v": _VERSION, "t": micros, "i": str(cursor.row_id)}).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def decode_keyset(token: str, invalid: Callable[[], Exception]) -> KeysetCursor:
    """Raises: el error que crea `invalid` si el cursor está mal formado o es de otra versión."""
    if len(token) > MAX_CURSOR_LENGTH:
        raise invalid()
    try:
        padded = token + "=" * (-len(token) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise invalid() from exc
    if not isinstance(payload, dict) or payload.get("v") != _VERSION:
        raise invalid()
    micros, raw_id = payload.get("t"), payload.get("i")
    if type(micros) is not int or not _MIN_MICROS <= micros <= _MAX_MICROS:
        raise invalid()
    if not isinstance(raw_id, str):
        raise invalid()
    try:
        row_id = uuid.UUID(raw_id)
    except ValueError as exc:
        raise invalid() from exc
    return KeysetCursor(_EPOCH + timedelta(microseconds=micros), row_id)
