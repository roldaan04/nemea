"""Utilidades de tests de Liga y participaciones."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.economy.ledger import Ledger
from app.modules.economy.models import Wallet
from app.modules.economy.rewards import open_wallet
from app.modules.profiles.models import Profile

# Miércoles 2 de diciembre de 2026, 12:00 en Madrid (11:00 UTC). Semana: lunes 30 de noviembre.
WEDNESDAY = datetime(2026, 12, 2, 11, tzinfo=UTC)
THIS_WEEK = date(2026, 11, 30)  # lunes de la semana de `WEDNESDAY`
WEEK_START = date(2026, 11, 30)
NEXT_MONDAY_UTC = datetime(2026, 12, 6, 23, tzinfo=UTC)  # lunes 7, 00:00 en Madrid


def add_profile(
    session: Session, user_id: uuid.UUID | None = None, *, coins: int | None = 10_000
) -> uuid.UUID:
    """Perfil mínimo válido con monedero (las participaciones dependen de `profiles`).

    Monedas de sobra por defecto (sin asiento): los tests que no son de economía no deben chocar
    con el coste de los Libres. Con `coins=None` el monedero se abre como en producción
    (`open_wallet`: bienvenida con su asiento), que es lo que usan los tests de economía.
    """
    user_id = user_id or uuid.uuid4()
    session.add(
        Profile(
            id=user_id,
            username=f"u{user_id.hex[:12]}",
            display_name="Atleta",
            birth_date=date(2000, 1, 1),
            terms_version="test",
            terms_accepted_at=WEDNESDAY,
            marketing_opt_in_updated_at=WEDNESDAY,
        )
    )
    session.flush()
    if coins is None:
        ledger = Ledger()
        open_wallet(session, ledger, user_id)
        ledger.flush(session, now=WEDNESDAY)
    else:
        # Saldo fijo para el test: las monedas semanales de esta semana se dan por abonadas.
        session.add(
            Wallet(user_id=user_id, coins=coins, diamonds=0, xp=0, weekly_coins_through=THIS_WEEK)
        )
    session.flush()
    return user_id


def new_key() -> str:
    return uuid.uuid4().hex


def availability(client: TestClient, headers: dict[str, str], challenge_id: uuid.UUID) -> Any:
    """`GET /challenges/{id}/availability`; devuelve el cuerpo."""
    response = client.get(f"/challenges/{challenge_id}/availability", headers=headers)
    assert response.status_code == 200, response.json()
    return response.json()


def start(
    client: TestClient,
    headers: dict[str, str],
    challenge_id: uuid.UUID,
    mode: str,
    *,
    key: str | None = None,
) -> Any:
    """`POST /participations`; devuelve la respuesta HTTP."""
    return client.post(
        "/participations",
        json={"challenge_id": str(challenge_id), "mode": mode},
        headers={**headers, "Idempotency-Key": key or new_key()},
    )


def begin_attempt(
    client: TestClient, headers: dict[str, str], participation_id: str, *, key: str | None = None
) -> Any:
    """`POST /participations/{id}/attempts`; devuelve la respuesta HTTP."""
    return client.post(
        f"/participations/{participation_id}/attempts",
        headers={**headers, "Idempotency-Key": key or new_key()},
    )


VIDEO = {"content_type": "video/mp4", "duration_ms": 30_000}


def start_recording(client: TestClient, headers: dict[str, str], attempt_id: str) -> Any:
    """`POST /attempts/{id}/recording`: desde aquí el intento cuenta como gastado."""
    return client.post(f"/attempts/{attempt_id}/recording", headers=headers)


def request_upload(
    client: TestClient,
    headers: dict[str, str],
    attempt_id: str,
    content_type: str = "video/mp4",
    *,
    recorded: bool = True,
) -> Any:
    """`POST /attempts/{id}/video-upload` (con el Storage falso, el vídeo queda «subido»).

    Por defecto marca antes la grabación, como hace la app.
    """
    if recorded:
        start_recording(client, headers, attempt_id)
    return client.post(
        f"/attempts/{attempt_id}/video-upload", json={"content_type": content_type}, headers=headers
    )


def record(
    client: TestClient,
    headers: dict[str, str],
    attempt_id: str,
    value: int,
    *,
    upload: bool = True,
    video: dict[str, Any] | None = None,
) -> Any:
    """Sube el vídeo (por defecto) y registra el resultado con él."""
    if upload:
        request_upload(client, headers, attempt_id)
    return client.post(
        f"/attempts/{attempt_id}/result",
        json={"value": value, "video": video or VIDEO},
        headers=headers,
    )


def play_attempt(
    client: TestClient, headers: dict[str, str], participation_id: str, value: int | None
) -> Any:
    """Empieza un intento y lo registra (`value`) o lo abandona ya grabando (`None`, cuenta como
    gastado); devuelve el JSON final."""
    started = begin_attempt(client, headers, participation_id).json()
    attempt_id = started["attempt_in_progress_id"]
    if value is None:
        start_recording(client, headers, attempt_id)
        return client.post(f"/attempts/{attempt_id}/abandon", headers=headers).json()
    return record(client, headers, attempt_id, value).json()


def validate(
    client: TestClient, headers: dict[str, str], attempt_id: str, value: int | None = None
) -> Any:
    """`POST /admin/attempts/{id}/validate` (con cabeceras de un revisor)."""
    body = {} if value is None else {"value": value}
    return client.post(f"/admin/attempts/{attempt_id}/validate", json=body, headers=headers)


def reject(client: TestClient, headers: dict[str, str], attempt_id: str, reason: str) -> Any:
    return client.post(
        f"/admin/attempts/{attempt_id}/reject", json={"reason": reason}, headers=headers
    )


def last_attempt_id(participation: dict[str, Any]) -> str:
    return str(participation["attempts"][-1]["id"])
