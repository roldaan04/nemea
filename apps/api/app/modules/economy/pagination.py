"""Cursor opaco de movimientos: keyset por `(created_at, id)` descendente (`app.core.keyset`)."""

from app.core.keyset import KeysetCursor, decode_keyset, encode_keyset
from app.modules.economy.errors import InvalidMovementCursorError

MovementCursor = KeysetCursor


def encode_cursor(cursor: MovementCursor) -> str:
    return encode_keyset(cursor)


def decode_cursor(token: str) -> MovementCursor:
    """Raises: InvalidMovementCursorError si está mal formado o es de otra versión."""
    return decode_keyset(token, InvalidMovementCursorError)
