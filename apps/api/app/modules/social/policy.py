"""Parámetros de la capa social (Fase 7, ADR 0008): configuración versionada, no números sueltos.

Cifras decididas el 2026-12-03 (provisionales): cualquier usuario crea hasta 3 grupos de hasta 50
miembros. Más grupos o miembros podrían ser ventaja de Premium (Fase 8): nunca dan puntos (R18).
"""

import secrets
import unicodedata
from dataclasses import dataclass
from typing import Final

# Sin caracteres confundibles (0/O, 1/I/L): el código también se dicta o se copia a mano.
INVITE_ALPHABET: Final = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
INVITE_CODE_LENGTH: Final = 8
INVITE_CODE_PATTERN: Final = rf"^[{INVITE_ALPHABET}]{{{INVITE_CODE_LENGTH}}}$"


@dataclass(frozen=True, slots=True)
class SocialConfig:
    version: str
    max_owned_groups: int
    max_group_members: int
    group_name_min: int
    group_name_max: int


SOCIAL_V1: Final = SocialConfig(
    version="social-v1",
    max_owned_groups=3,
    max_group_members=50,
    group_name_min=3,
    group_name_max=40,
)
CURRENT_SOCIAL: Final = SOCIAL_V1


def new_invite_code() -> str:
    """Código aleatorio criptográfico (31^8 ≈ 8,5·10^11 combinaciones)."""
    return "".join(secrets.choice(INVITE_ALPHABET) for _ in range(INVITE_CODE_LENGTH))


def normalize_invite_code(raw: str) -> str:
    """Mayúsculas y sin espacios ni guiones: «abcd-efgh» y «ABCDEFGH» son el mismo código."""
    return raw.strip().replace("-", "").replace(" ", "").upper()


def normalize_group_name(raw: str, config: SocialConfig = CURRENT_SOCIAL) -> str | None:
    """Nombre limpio (NFC, espacios colapsados) o `None` si no es válido.

    Rechaza caracteres de control e invisibles (de formato, categoría `Cf`), igual que el nombre
    visible del perfil, para que nadie oculte texto en el nombre del grupo.
    """
    name = " ".join(unicodedata.normalize("NFC", raw).split())
    if not config.group_name_min <= len(name) <= config.group_name_max:
        return None
    if any(unicodedata.category(char) in {"Cc", "Cf", "Co", "Cs"} for char in name):
        return None
    return name
