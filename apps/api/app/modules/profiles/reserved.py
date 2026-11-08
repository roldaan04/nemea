"""Nombres de usuario reservados (evitan suplantaciones de la marca y del equipo).

Depende de la marca: si cambia el nombre de la app (decisiones-pendientes #14), actualiza
`RESERVED_TERMS`.
"""

import re
import unicodedata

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


_WORD = re.compile(r"[a-z]+")


def has_reserved_word(text: str) -> bool:
    """`True` si un texto libre (nombre visible) usa un término reservado como palabra completa.

    Decisión (2026-11-08): sin distinguir mayúsculas, tildes ni formas de ancho completo; los
    dígitos y signos separan palabras («NEMEA Oficial», «Juan (admin)», «nemea2» se bloquean;
    «Administrativo Pepe» y «Nemeafan», no). Es más estricto que el username porque un nombre
    visible admite espacios y cualquier posición.
    """
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return any(word in RESERVED_TERMS for word in _WORD.findall(folded))
