"""Modelos de perfil.

`profiles.id` es el id del usuario en Supabase Auth (claim `sub`). No hay FK a `auth.users`:
ese esquema no existe en el PostgreSQL local ni en tests, y acoplaría Alembic al esquema
interno de Supabase (ADR 0002, decisión provisional).
"""

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint(
            r"username ~ '^[a-z0-9_.]{3,20}$' AND username !~ '(^\.|\.$|\.\.)'",
            name="username_format",
        ),
        CheckConstraint("char_length(display_name) BETWEEN 1 AND 30", name="display_name_length"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    # Siempre en minúsculas (lo garantiza el CHECK): el índice único hace la unicidad
    # insensible a mayúsculas.
    username: Mapped[str] = mapped_column(String(20), unique=True)
    display_name: Mapped[str] = mapped_column(String(30))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    # Dato privado: nunca se devuelve en la API ni se edita (correcciones por soporte).
    birth_date: Mapped[date] = mapped_column(Date)
    terms_version: Mapped[str] = mapped_column(String(32))
    terms_accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    marketing_opt_in: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Prueba de cuándo se dio o retiró el consentimiento comercial (RGPD).
    marketing_opt_in_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    username_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AccountDeletion(Base):
    """Lápida de cuentas borradas: impide que un access token aún vigente recree el perfil.

    Solo guarda el UUID (sin datos personales).
    """

    __tablename__ = "account_deletions"

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
