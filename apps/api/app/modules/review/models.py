"""Personal con permiso para revisar intentos (validación por vídeo, Fase 4).

El rol vive en la BD de la API, no en los claims del token: se concede y retira con
`app.scripts.review grant|revoke` y queda auditado. Borrar la cuenta borra también el rol.
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StaffMember(Base):
    __tablename__ = "staff_members"
    __table_args__ = (CheckConstraint("role IN ('validator', 'admin')", name="role_valid"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(12))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
