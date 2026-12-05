"""Modelos de avisos (Fase 7, ADR 0008): feed de actividad (también cola de push) y dispositivos.

Un `ActivityEvent` es a la vez la entrada del feed y el mensaje pendiente de enviar por push
(patrón outbox): se inserta en la misma transacción que el hecho que lo provoca, así que no hay
aviso de algo que no pasó ni hecho sin aviso.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ActivityEvent(Base):
    __tablename__ = "activity_events"
    __table_args__ = (
        CheckConstraint(
            "push_status IN ('pending', 'sent', 'skipped', 'failed')", name="push_status_valid"
        ),
        Index("ix_activity_events_feed", "user_id", "created_at", "id"),
        Index(
            "ix_activity_events_push_pending",
            "created_at",
            postgresql_where=text("push_status = 'pending'"),
        ),
        # Un recordatorio de Liga por persona y semana (decisión #31): lo garantiza la BD.
        Index(
            "uq_activity_events_league_reminder",
            "user_id",
            text("(payload->>'week')"),
            unique=True,
            postgresql_where=text("kind = 'league_reminder'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(30))
    # Quien lo provoca; si borra la cuenta el aviso queda sin autor (SET NULL), no desaparece.
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL")
    )
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    title: Mapped[str] = mapped_column(String(80))
    body: Mapped[str] = mapped_column(Text)
    link: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    push_status: Mapped[str] = mapped_column(String(10))
    push_attempts: Mapped[int] = mapped_column(Integer, default=0)
    # Horas de silencio: el push no sale antes de este instante (nulo = en cuanto se pueda).
    push_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PushToken(Base):
    """Token de Expo de un dispositivo. Si otro usuario inicia sesión en el mismo móvil, el token
    pasa a ese usuario (un dispositivo solo recibe avisos de quien tiene la sesión)."""

    __tablename__ = "push_tokens"

    token: Mapped[str] = mapped_column(String(200), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class NotificationPreferences(Base):
    """Qué avisos quiere recibir por push cada usuario (decisión #31). Sin fila = todo activado y
    horas de silencio activadas. El feed recibe siempre todo."""

    __tablename__ = "notification_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    social: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    validations: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    reminders: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    ranking: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    achievements: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    quiet_hours: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
