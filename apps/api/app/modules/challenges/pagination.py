"""Cursor opaco del catálogo (paginación keyset por `(sort_order, id)`).

Es opaco para el cliente: puede cambiar de formato sin romper apps instaladas (se versiona con
`v`). No se firma porque no protege nada: manipularlo solo permitiría paginar el catálogo
público desde otro punto. Aun así se valida estrictamente y va **ligado al filtro** con el que se
creó: reutilizarlo con otro filtro es `invalid_cursor` (evita páginas incoherentes).
"""

import base64
import binascii
import json
import uuid
from dataclasses import dataclass

from app.modules.challenges.errors import InvalidCursorError

_VERSION = 1
_MAX_LENGTH = 200
# Rango de `challenges.sort_order` (INTEGER de PostgreSQL). Fuera de él, la consulta fallaría en
# la BD con un 500 en lugar de un 422 (auditoría I3).
_SORT_ORDER_MIN = -(2**31)
_SORT_ORDER_MAX = 2**31 - 1


@dataclass(frozen=True, slots=True)
class CatalogCursor:
    """Último elemento entregado y filtro de la consulta que lo produjo."""

    sort_order: int
    challenge_id: uuid.UUID
    league_eligible: bool | None


def encode_cursor(cursor: CatalogCursor) -> str:
    payload = {
        "v": _VERSION,
        "s": cursor.sort_order,
        "i": str(cursor.challenge_id),
        "l": cursor.league_eligible,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def decode_cursor(token: str, *, league_eligible: bool | None) -> CatalogCursor:
    """Decodifica y valida un cursor para la consulta actual.

    Raises:
        InvalidCursorError: si el cursor está mal formado, es de otra versión o se creó con un
            valor de `league_eligible` distinto del de esta consulta.
    """
    if len(token) > _MAX_LENGTH:
        raise InvalidCursorError
    try:
        padded = token + "=" * (-len(token) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise InvalidCursorError from exc
    return _parse(payload, league_eligible=league_eligible)


def _parse(payload: object, *, league_eligible: bool | None) -> CatalogCursor:
    if not isinstance(payload, dict) or payload.get("v") != _VERSION:
        raise InvalidCursorError
    sort_order, raw_id, cursor_filter = payload.get("s"), payload.get("i"), payload.get("l")
    # `type(...) is int` excluye bool (subclase de int en Python).
    if type(sort_order) is not int or not isinstance(raw_id, str):
        raise InvalidCursorError
    if not _SORT_ORDER_MIN <= sort_order <= _SORT_ORDER_MAX:
        raise InvalidCursorError
    if cursor_filter not in (True, False, None) or cursor_filter is not league_eligible:
        raise InvalidCursorError
    try:
        challenge_id = uuid.UUID(raw_id)
    except ValueError as exc:
        raise InvalidCursorError from exc
    return CatalogCursor(sort_order, challenge_id, cursor_filter)
