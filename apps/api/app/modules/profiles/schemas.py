"""Contratos de entrada y salida del perfil.

`extra="forbid"`: un campo no previsto (p. ej. `birth_date` en un PATCH) es un 422, no se ignora
en silencio. Las reglas de negocio (formato del username, edad…) se validan en el servicio para
devolver códigos de error de dominio claros.
"""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.profiles.policy import UsernameProblem

# Límite holgado de longitud en la entrada: el formato exacto lo valida el servicio.
_RAW_TEXT = Field(max_length=64)


class ProfileCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = _RAW_TEXT
    display_name: str = _RAW_TEXT
    birth_date: date
    terms_version: str = Field(max_length=32)
    terms_accepted: bool
    marketing_opt_in: bool = False


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str | None = Field(default=None, max_length=64)
    display_name: str | None = Field(default=None, max_length=64)
    marketing_opt_in: bool | None = None


class MeResponse(BaseModel):
    """Perfil propio. Nunca incluye `birth_date`."""

    id: uuid.UUID
    email: str | None = Field(description="Email de Supabase Auth (no se guarda en la API)")
    username: str
    display_name: str
    avatar_url: str | None
    marketing_opt_in: bool
    terms_version: str
    created_at: datetime
    username_change_available_at: datetime | None = Field(
        description="Si no es nulo, el username no puede cambiarse hasta esa fecha."
    )


class UsernameAvailability(BaseModel):
    username: str = Field(description="Username normalizado (minúsculas)")
    available: bool
    reason: UsernameProblem | Literal["taken"] | None = None
