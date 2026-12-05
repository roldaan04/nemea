"""Registro de auditoría del panel de revisión (ADR 0012).

Cada acción del personal queda en `admin_audit_log` en la MISMA transacción que la acción: si la
acción se deshace, el asiento también. Solo ids y cifras: nada de texto personal.
"""

import uuid
from typing import Any

import structlog
from sqlalchemy.orm import Session

from app.modules.review.models import AdminAuditEntry

logger = structlog.get_logger(__name__)


def record(
    session: Session,
    actor_id: uuid.UUID | None,
    action: str,
    *,
    target_user_id: uuid.UUID | None = None,
    attempt_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Añade un asiento (lo confirma quien llama con su `commit`). `actor_id` nulo = terminal."""
    session.add(
        AdminAuditEntry(
            actor_id=actor_id,
            action=action,
            target_user_id=target_user_id,
            attempt_id=attempt_id,
            details=details or {},
        )
    )
    logger.info(
        "admin_action",
        action=action,
        actor_id=str(actor_id) if actor_id else None,
        attempt_id=str(attempt_id) if attempt_id else None,
    )
