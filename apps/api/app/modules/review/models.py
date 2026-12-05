"""Personal con permiso para revisar intentos y registro de auditoría del panel.

El rol vive en la BD de la API, no en los claims del token: se concede y retira con
`app.scripts.review grant|revoke` y queda auditado. Borrar la cuenta borra también el rol.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

AUDIT_ACTIONS = (
    "attempt_validated",
    "attempt_rejected",
    "queue_viewed",
    "staff_granted",
    "staff_revoked",
)


class StaffMember(Base):
    __tablename__ = "staff_members"
    __table_args__ = (CheckConstraint("role IN ('validator', 'admin')", name="role_valid"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(12))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AdminAuditEntry(Base):
    """Asiento inmutable de una acción del personal (ADR 0012).

    Un trigger impide `UPDATE` y `DELETE`, salvo anonimizar `actor_id`/`target_user_id` cuando se
    borra la cuenta (FK `SET NULL`). Guarda ids y cifras, nunca texto personal: el motivo de un
    rechazo vive en el intento.
    """

    __tablename__ = "admin_audit_log"
    __table_args__ = (
        CheckConstraint(
            "action IN (" + ", ".join(f"'{a}'" for a in AUDIT_ACTIONS) + ")", name="action_valid"
        ),
        Index("ix_admin_audit_log_actor_created", "actor_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(30))
    target_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL")
    )
    attempt_id: Mapped[uuid.UUID | None]
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
