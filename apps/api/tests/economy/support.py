"""Utilidades de tests de economía: monedero vía API, movimientos y coherencia libro ↔ saldo."""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.economy.models import Wallet
from app.modules.economy.settlement import settle_due_weeks
from app.modules.ranking.models import LedgerEntry
from tests.participations.conftest import Player
from tests.participations.support import WEDNESDAY, last_attempt_id, play_attempt, start, validate

NEXT_WEDNESDAY = WEDNESDAY + timedelta(days=7)
# Cierre de la semana de `WEDNESDAY` (lunes 7 de diciembre 00:00 en Madrid + 24 h).
WEEK_CLOSES_AT = datetime(2026, 12, 7, 23, tzinfo=UTC)
MADRID = ZoneInfo("Europe/Madrid")


def settle(session: Session, now: datetime = WEEK_CLOSES_AT) -> list[date]:
    """Cierra las semanas ya cerrables (como `app.scripts.settle_weeks`)."""
    return settle_due_weeks(session, now=now, business_timezone=MADRID)


def wallet(client: TestClient, player: Player) -> dict[str, Any]:
    response = client.get("/me/wallet", headers=player.headers)
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = response.json()
    return body


def movements(client: TestClient, player: Player) -> list[dict[str, Any]]:
    response = client.get("/me/wallet/movements", params={"limit": 50}, headers=player.headers)
    assert response.status_code == 200, response.json()
    items: list[dict[str, Any]] = response.json()["items"]
    return items


def reasons(client: TestClient, player: Player, asset: str) -> list[tuple[str, int]]:
    """(motivo, delta) de un activo, ordenados. Los asientos de una misma transacción comparten
    instante, así que su orden relativo no es significativo."""
    return sorted(
        (m["reason"], m["delta"]) for m in movements(client, player) if m["asset"] == asset
    )


def validated_entry(
    client: TestClient,
    player: Player,
    reviewer: Player,
    challenge_id: uuid.UUID,
    value: int,
    *,
    mode: str = "league",
) -> dict[str, Any]:
    """Participación con un intento validado; devuelve la participación tras validar."""
    created = start(client, player.headers, challenge_id, mode)
    assert created.status_code == 201, created.json()
    played = play_attempt(client, player.headers, created.json()["id"], value)
    response = validate(client, reviewer.headers, last_attempt_id(played))
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = client.get(
        f"/participations/{played['id']}", headers=player.headers
    ).json()
    return body


def assert_wallet_matches_ledger(session: Session, user_id: uuid.UUID) -> None:
    """El monedero es la proyección del libro: cada saldo = suma de sus asientos."""
    session.expire_all()
    current = session.get(Wallet, user_id)
    assert current is not None
    for asset in ("coins", "diamonds", "xp"):
        total = session.scalar(
            select(func.coalesce(func.sum(LedgerEntry.delta), 0)).where(
                LedgerEntry.user_id == user_id, LedgerEntry.asset == asset
            )
        )
        assert getattr(current, asset) == total, asset
