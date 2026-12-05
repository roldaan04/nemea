"""Envío de avisos por push con Expo Push API (Fase 7, ADR 0008).

`deliver_pending` vacía la cola (`activity_events.push_status = 'pending'`): un mensaje por
dispositivo del destinatario, en lotes de ≤ 100 (límite de Expo). Se ejecuta tras la respuesta de
las peticiones que crean avisos (`BackgroundTasks`) y como script (`app.scripts.send_notifications`)
por si un envío quedó a medias. `FOR UPDATE SKIP LOCKED` evita que dos ejecutores envíen lo mismo.

Deuda conocida: no se consultan los *receipts* de Expo (confirmación de entrega por APNs/FCM);
solo los *tickets* inmediatos. `DeviceNotRegistered` en el ticket borra el token.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol

import httpx2
import structlog
from pydantic import SecretStr
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.modules.notifications.models import ActivityEvent, PushToken

logger = structlog.get_logger(__name__)

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"
EXPO_BATCH_SIZE = 100
PUSH_HTTP_TIMEOUT_SECONDS = 10.0
MAX_PUSH_ATTEMPTS = 3
# Un aviso que no salió en este plazo ya no se empuja (llegaría tarde); sigue en el feed.
PUSH_MAX_AGE = timedelta(hours=1)
DEVICE_NOT_REGISTERED = "DeviceNotRegistered"


@dataclass(frozen=True, slots=True)
class PushMessage:
    token: str
    title: str
    body: str
    data: dict[str, Any]


@dataclass(frozen=True, slots=True)
class PushTicket:
    ok: bool
    error: str | None = None


class PushUnavailableError(Exception):
    """Expo no respondió o rechazó el lote entero: se reintenta más tarde."""


class PushClient(Protocol):
    def send(self, messages: list[PushMessage]) -> list[PushTicket]:
        """Envía ≤ 100 mensajes; devuelve un ticket por mensaje, en el mismo orden.

        Raises:
            PushUnavailableError: fallo de red o respuesta inválida.
        """


class ExpoPushClient:
    def __init__(
        self,
        access_token: SecretStr | None = None,
        timeout: float = PUSH_HTTP_TIMEOUT_SECONDS,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        self._access_token = access_token
        self._timeout = timeout
        self._transport = transport

    def send(self, messages: list[PushMessage]) -> list[PushTicket]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if self._access_token is not None:
            headers["Authorization"] = f"Bearer {self._access_token.get_secret_value()}"
        payload = [
            {"to": m.token, "title": m.title, "body": m.body, "data": m.data, "sound": "default"}
            for m in messages
        ]
        try:
            with httpx2.Client(timeout=self._timeout, transport=self._transport) as client:
                response = client.post(EXPO_PUSH_URL, json=payload, headers=headers)
        except httpx2.HTTPError as exc:
            logger.warning("push_request_failed", error_type=type(exc).__name__)
            raise PushUnavailableError from exc
        if response.is_error:
            logger.warning("push_rejected", status_code=response.status_code)
            raise PushUnavailableError
        tickets = _parse_tickets(response)
        if len(tickets) != len(messages):
            raise PushUnavailableError
        return tickets


def _parse_tickets(response: httpx2.Response) -> list[PushTicket]:
    try:
        data = response.json().get("data")
    except (ValueError, AttributeError) as exc:
        raise PushUnavailableError from exc
    if not isinstance(data, list):
        raise PushUnavailableError
    tickets = []
    for item in data:
        if not isinstance(item, dict):
            raise PushUnavailableError
        details = item.get("details")
        error = details.get("error") if isinstance(details, dict) else None
        tickets.append(PushTicket(ok=item.get("status") == "ok", error=error))
    return tickets


@dataclass(slots=True)
class DeliveryReport:
    sent: int = 0
    skipped: int = 0
    failed: int = 0
    retrying: int = 0


def deliver_pending(
    session: Session, client: PushClient, *, now: datetime, limit: int = 200
) -> DeliveryReport:
    """Envía los avisos pendientes más antiguos (hasta `limit`). Hace commit."""
    report = DeliveryReport()
    pending = list(
        session.scalars(
            select(ActivityEvent)
            .where(
                ActivityEvent.push_status == "pending",
                or_(ActivityEvent.push_after.is_(None), ActivityEvent.push_after <= now),
            )
            .order_by(ActivityEvent.created_at, ActivityEvent.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    )
    fresh = []
    for event in pending:
        # Un aviso aplazado por horas de silencio cuenta su antigüedad desde que puede salir.
        if now - (event.push_after or event.created_at) > PUSH_MAX_AGE:
            event.push_status = "skipped"
            report.skipped += 1
        else:
            fresh.append(event)
    tokens = _tokens_by_user(session, {event.user_id for event in fresh})
    outbox: list[tuple[ActivityEvent, PushMessage]] = []
    for event in fresh:
        devices = tokens.get(event.user_id, [])
        if not devices:
            event.push_status = "skipped"
            report.skipped += 1
            continue
        outbox.extend((event, _message(event, token)) for token in devices)
    _send(session, client, outbox, report)
    session.commit()
    if pending:
        logger.info(
            "push_delivered", sent=report.sent, skipped=report.skipped, failed=report.failed
        )
    return report


def _send(
    session: Session,
    client: PushClient,
    outbox: list[tuple[ActivityEvent, PushMessage]],
    report: DeliveryReport,
) -> None:
    delivered: set[ActivityEvent] = set()
    unavailable: set[ActivityEvent] = set()
    dead_tokens: list[str] = []
    for start in range(0, len(outbox), EXPO_BATCH_SIZE):
        batch = outbox[start : start + EXPO_BATCH_SIZE]
        try:
            tickets = client.send([message for _, message in batch])
        except PushUnavailableError:
            unavailable.update(event for event, _ in batch)
            continue
        for (event, message), ticket in zip(batch, tickets, strict=True):
            if ticket.ok:
                delivered.add(event)
            elif ticket.error == DEVICE_NOT_REGISTERED:
                dead_tokens.append(message.token)
            else:
                unavailable.add(event)
    _settle({event for event, _ in outbox}, delivered, unavailable, report)
    if dead_tokens:
        session.execute(delete(PushToken).where(PushToken.token.in_(dead_tokens)))


def _settle(
    events: set[ActivityEvent],
    delivered: set[ActivityEvent],
    unavailable: set[ActivityEvent],
    report: DeliveryReport,
) -> None:
    """Estado final de cada aviso. Basta un dispositivo que lo reciba para darlo por enviado."""
    for event in events:
        if event in delivered:
            event.push_status = "sent"
            report.sent += 1
        elif event in unavailable:
            event.push_attempts += 1
            if event.push_attempts >= MAX_PUSH_ATTEMPTS:
                event.push_status = "failed"
                report.failed += 1
            else:
                report.retrying += 1
        else:  # todos sus dispositivos estaban dados de baja
            event.push_status = "skipped"
            report.skipped += 1


def _tokens_by_user(session: Session, user_ids: set[uuid.UUID]) -> dict[uuid.UUID, list[str]]:
    result: dict[uuid.UUID, list[str]] = defaultdict(list)
    if user_ids:
        for user_id, token in session.execute(
            select(PushToken.user_id, PushToken.token)
            .where(PushToken.user_id.in_(list(user_ids)))
            .order_by(PushToken.token)
        ):
            result[user_id].append(token)
    return result


def _message(event: ActivityEvent, token: str) -> PushMessage:
    return PushMessage(
        token=token,
        title=event.title,
        body=event.body,
        data={"url": event.link, "event_id": str(event.id), "kind": event.kind},
    )
