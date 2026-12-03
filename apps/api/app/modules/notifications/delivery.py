"""Lanzar el envío de push tras la respuesta HTTP (sin colas ni workers: YAGNI, ADR 0008).

El aviso ya está confirmado en la BD (outbox); si este envío falla o el proceso muere, el script
`app.scripts.send_notifications` lo recoge después.
"""

from datetime import UTC, datetime

import structlog
from fastapi import BackgroundTasks, Request
from sqlalchemy.orm import Session, sessionmaker

from app.modules.notifications.push import PushClient, deliver_pending

logger = structlog.get_logger(__name__)


def schedule_push(tasks: BackgroundTasks, request: Request) -> None:
    """Programa un envío de los avisos pendientes tras responder. Sin cliente de push
    configurado (tests, push desactivado), no hace nada: los avisos siguen en el feed."""
    client: PushClient | None = request.app.state.push_client
    if client is None:
        return
    tasks.add_task(run_delivery, request.app.state.session_factory, client)


def run_delivery(session_factory: sessionmaker[Session], client: PushClient) -> None:
    try:
        with session_factory() as session:
            deliver_pending(session, client, now=datetime.now(UTC))
    except Exception:
        # Tarea en segundo plano: no hay a quién propagar. Se registra y el script reintenta.
        logger.exception("push_delivery_failed")
