"""Envía por push los avisos que quedaron pendientes (Fase 7, ADR 0008).

Normalmente salen solos tras la petición que los crea; este script recoge lo que quedara a
medias (proceso reiniciado, Expo caído). Idempotente: lánzalo a mano o desde un cron cada pocos
minutos.

    uv run python -m app.scripts.send_notifications
"""

from collections.abc import Callable
from datetime import UTC, datetime

from app.core.config import get_settings
from app.core.database import create_db_engine, create_session_factory
from app.modules.notifications.push import ExpoPushClient, PushClient, deliver_pending


def run(
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    client: PushClient | None = None,
) -> str:
    """Vacía la cola y devuelve el texto a mostrar (testeable sin capturar stdout)."""
    settings = get_settings()
    if client is None and not settings.push_notifications_enabled:
        return "Push desactivado (PUSH_NOTIFICATIONS_ENABLED=false): no se envía nada."
    client = client or ExpoPushClient(settings.expo_push_access_token)
    engine = create_db_engine(settings.database_url)
    try:
        with create_session_factory(engine)() as session:
            report = deliver_pending(session, client, now=now())
    finally:
        engine.dispose()
    return (
        f"Enviados: {report.sent} · sin dispositivo o caducados: {report.skipped} · "
        f"reintentarán: {report.retrying} · fallidos: {report.failed}."
    )


def main() -> None:
    print(run())  # noqa: T201 - salida de un script de CLI


if __name__ == "__main__":
    main()
