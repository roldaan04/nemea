"""Reglas del perfil: edad mínima, términos vigentes, formato y cambios de username.

Funciones puras (sin BD ni HTTP) para poder probar cada caso límite de forma aislada. Los
valores de política viven aquí, versionados, y no repartidos por el código.
"""

import re
import unicodedata
from datetime import date, datetime, timedelta
from enum import StrEnum

from app.modules.profiles.reserved import is_reserved

# Decidido (2026-11-05), pendiente de revisión legal antes de publicar (decisiones-pendientes #15).
MIN_AGE_YEARS = 14
MAX_AGE_YEARS = 120
# Versión de los Términos y la Política de privacidad que se acepta al registrarse. La app
# envía la versión que ha mostrado; si no coincide, debe actualizarse (409 terms_outdated).
CURRENT_TERMS_VERSION = "2026-11-05"
USERNAME_CHANGE_COOLDOWN = timedelta(days=30)

USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 20
DISPLAY_NAME_MAX_LENGTH = 30
_USERNAME_CHARSET = re.compile(rf"^[a-z0-9_.]{{{USERNAME_MIN_LENGTH},{USERNAME_MAX_LENGTH}}}$")
# Categorías Unicode prohibidas en nombres visibles: control (Cc), formato/invisibles (Cf),
# separadores de línea/párrafo (Zl, Zp) y no asignados (Cn).
_FORBIDDEN_CATEGORIES = frozenset({"Cc", "Cf", "Zl", "Zp", "Cn"})


class UsernameProblem(StrEnum):
    INVALID = "invalid"
    RESERVED = "reserved"


def normalize_username(raw: str) -> str:
    """Los usernames son únicos sin distinguir mayúsculas: se guardan en minúsculas."""
    return raw.strip().lower()


def username_problem(username: str) -> UsernameProblem | None:
    """Motivo por el que un username (normalizado) no es válido, o `None` si lo es."""
    if (
        not _USERNAME_CHARSET.match(username)
        or username.startswith(".")
        or username.endswith(".")
        or ".." in username
    ):
        return UsernameProblem.INVALID
    if is_reserved(username):
        return UsernameProblem.RESERVED
    return None


def normalize_display_name(raw: str) -> str | None:
    """Nombre visible recortado y en forma NFC, o `None` si no es válido."""
    name = unicodedata.normalize("NFC", raw.strip())
    if not 1 <= len(name) <= DISPLAY_NAME_MAX_LENGTH:
        return None
    if any(unicodedata.category(char) in _FORBIDDEN_CATEGORIES for char in name):
        return None
    return name


def age_on(birth_date: date, today: date) -> int:
    """Años cumplidos en `today`.

    Quien nació un 29 de febrero cumple años el 1 de marzo en años no bisiestos (criterio
    conservador: nunca adelanta la edad).
    """
    had_birthday = (today.month, today.day) >= (birth_date.month, birth_date.day)
    return today.year - birth_date.year - (0 if had_birthday else 1)


def is_plausible_birth_date(birth_date: date, today: date) -> bool:
    return birth_date <= today and age_on(birth_date, today) <= MAX_AGE_YEARS


def meets_minimum_age(birth_date: date, today: date) -> bool:
    return age_on(birth_date, today) >= MIN_AGE_YEARS


def username_change_available_at(changed_at: datetime | None, now: datetime) -> datetime | None:
    """Cuándo podrá volver a cambiarse el username, o `None` si ya puede.

    Crear el perfil no cuenta como cambio: el primer cambio está permitido en cualquier momento.
    """
    if changed_at is None:
        return None
    available_at = changed_at + USERNAME_CHANGE_COOLDOWN
    return available_at if available_at > now else None
