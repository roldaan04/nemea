"""Utilidades de tests de Liga y participaciones."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.profiles.models import Profile

# Miércoles 2 de diciembre de 2026, 12:00 en Madrid (11:00 UTC). Semana: lunes 30 de noviembre.
WEDNESDAY = datetime(2026, 12, 2, 11, tzinfo=UTC)
WEEK_START = date(2026, 11, 30)
NEXT_MONDAY_UTC = datetime(2026, 12, 6, 23, tzinfo=UTC)  # lunes 7, 00:00 en Madrid


def add_profile(session: Session, user_id: uuid.UUID | None = None) -> uuid.UUID:
    """Perfil mínimo válido (las participaciones dependen de `profiles`)."""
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
    return user_id


def new_key() -> str:
    return uuid.uuid4().hex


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


def record(client: TestClient, headers: dict[str, str], attempt_id: str, value: int) -> Any:
    return client.post(f"/attempts/{attempt_id}/result", json={"value": value}, headers=headers)


def play_attempt(
    client: TestClient, headers: dict[str, str], participation_id: str, value: int | None
) -> Any:
    """Empieza un intento y lo registra (`value`) o lo abandona (`None`); devuelve el JSON final."""
    started = begin_attempt(client, headers, participation_id).json()
    attempt_id = started["attempt_in_progress_id"]
    if value is None:
        return client.post(f"/attempts/{attempt_id}/abandon", headers=headers).json()
    return record(client, headers, attempt_id, value).json()
