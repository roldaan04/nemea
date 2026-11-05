"""Nombres de usuario reservados (evitan suplantaciones de la marca y del equipo).

Depende de la marca: si cambia el nombre de la app (decisiones-pendientes #14), actualiza
`RESERVED_TERMS`.
"""

import re

# Términos que no pueden usarse como "segmento" del username: ni solos, ni al principio o al
# final separados por `_`, `.` o dígitos. Así se bloquea `admin`, `admin_juan`, `juan.admin`,
# `nemea2`… pero NO `administrativo` ni `nemeafan` (solo lo contienen dentro de una palabra).
RESERVED_TERMS: tuple[str, ...] = ("nemea", "admin", "soporte")

# Coincidencias exactas adicionales.
RESERVED_EXACT: frozenset[str] = frozenset(
    {
        "administrator",
        "administrador",
        "ajustes",
        "api",
        "ayuda",
        "equipo",
        "help",
        "me",
        "moderador",
        "moderator",
        "null",
        "official",
        "oficial",
        "root",
        "settings",
        "sistema",
        "staff",
        "support",
        "system",
        "team",
        "undefined",
    }
)

_SEPARATOR = r"[_.0-9]"
_RESERVED_SEGMENT = re.compile(
    rf"^(?:{'|'.join(RESERVED_TERMS)})(?:{_SEPARATOR}|$)"
    rf"|(?:^|{_SEPARATOR})(?:{'|'.join(RESERVED_TERMS)})$"
)


def is_reserved(username: str) -> bool:
    """`True` si el username (ya normalizado a minúsculas) está reservado."""
    return username in RESERVED_EXACT or _RESERVED_SEGMENT.search(username) is not None
