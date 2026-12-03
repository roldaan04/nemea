"""Asientos de monedas, diamantes y XP con su saldo (CLAUDE.md, regla 4).

`Ledger` acumula los asientos de una transacción y `flush` los escribe juntos:

1. Inserta cada asiento con su clave idempotente (`ON CONFLICT DO NOTHING`). Un asiento que ya
   existía no vuelve a sumar: reintentos y dobles toques no duplican nada.
2. Suma al monedero (`wallets`) solo lo realmente insertado, **en orden de `user_id`**. Toda
   transacción que toca monederos lo hace al final y en el mismo orden, así que dos
   transacciones nunca se esperan en ciclo (sin interbloqueos), aunque una toque monederos de
   varios jugadores (recálculo de un grupo, cierre de temporada).
3. Si la XP cruza uno o varios umbrales de nivel, deja una celebración `level_up` (R23). Si ya
   había una sin ver, la amplía: una sola animación «del nivel 1 al 3» con toda la XP ganada.

Nunca hace commit: va en la transacción de quien lo usa.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.economy.levels import level_for
from app.modules.economy.models import Celebration, Wallet
from app.modules.ranking.models import LedgerEntry

WALLET_ASSETS = ("coins", "diamonds", "xp")
# Bonus de Liga reservado de la economía v1 (ADR 0007). Ya no se escribe, pero sus asientos siguen
# en el libro y en los movimientos como historial.
LEGACY_LEAGUE_BONUS_ASSET = "coins_league_bonus"


@dataclass(frozen=True, slots=True)
class PendingEntry:
    user_id: uuid.UUID
    asset: str
    delta: int
    reason: str
    idempotency_key: str
    participation_id: uuid.UUID | None = None
    season_id: str | None = None
    week_start: date | None = None


@dataclass
class Ledger:
    """Asientos pendientes de una transacción."""

    entries: list[PendingEntry] = field(default_factory=list)

    def add(self, entry: PendingEntry) -> None:
        if entry.delta != 0:
            self.entries.append(entry)

    def flush(self, session: Session, *, now: datetime) -> list[PendingEntry]:
        """Escribe los asientos y actualiza los monederos. Devuelve los realmente aplicados.

        Raises:
            LookupError: si un asiento es de un usuario sin monedero (no debería ocurrir: cada
                perfil tiene monedero desde que se crea).
        """
        pending, self.entries = self.entries, []
        applied = [entry for entry in pending if _insert(session, entry, now)]
        by_user: dict[uuid.UUID, list[PendingEntry]] = defaultdict(list)
        for entry in applied:
            by_user[entry.user_id].append(entry)
        for user_id in sorted(by_user, key=str):
            _apply_to_wallet(session, user_id, by_user[user_id], now)
        return applied


def _insert(session: Session, entry: PendingEntry, now: datetime) -> bool:
    inserted = session.scalar(
        insert(LedgerEntry)
        .values(
            id=uuid.uuid4(),
            user_id=entry.user_id,
            asset=entry.asset,
            delta=entry.delta,
            reason=entry.reason,
            idempotency_key=entry.idempotency_key,
            participation_id=entry.participation_id,
            season_id=entry.season_id,
            week_start=entry.week_start,
            created_at=now,
        )
        .on_conflict_do_nothing(index_elements=[LedgerEntry.idempotency_key])
        .returning(LedgerEntry.id)
    )
    return inserted is not None


def _apply_to_wallet(
    session: Session, user_id: uuid.UUID, entries: list[PendingEntry], now: datetime
) -> None:
    totals = {asset: sum(e.delta for e in entries if e.asset == asset) for asset in WALLET_ASSETS}
    values: dict[str, object] = {
        asset: getattr(Wallet, asset) + delta for asset, delta in totals.items() if delta
    }
    if not values:
        return
    values["updated_at"] = now
    xp_after = session.scalar(
        update(Wallet).where(Wallet.user_id == user_id).values(**values).returning(Wallet.xp)
    )
    if xp_after is None:
        raise LookupError(f"Monedero inexistente: {user_id}")
    xp_gained = totals["xp"]
    level_before, level_after = level_for(xp_after - xp_gained), level_for(xp_after)
    if level_after > level_before or xp_gained > 0:
        _celebrate_level_up(session, user_id, (level_before, level_after), xp_gained, now)


def _celebrate_level_up(
    session: Session,
    user_id: uuid.UUID,
    levels: tuple[int, int],
    xp_gained: int,
    now: datetime,
) -> None:
    """Una sola celebración por subida (R23): si hay otra sin ver, se amplía hasta el nivel nuevo
    y suma la XP (también la que llega sin subir, p. ej. un logro tras la validación).

    `payload`: `from_level` (de dónde se parte), `level` (al que se llega) y `xp_gained`.
    """
    level_before, level_after = levels
    pending = session.scalar(
        select(Celebration)
        .where(
            Celebration.user_id == user_id,
            Celebration.kind == "level_up",
            Celebration.seen_at.is_(None),
        )
        .order_by(Celebration.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    if pending is not None:
        previous = pending.payload
        # Las celebraciones de la v1 no traían `from_level`: partían del nivel anterior.
        from_level = int(previous.get("from_level", int(previous["level"]) - 1))
        gained = (
            _xp_in_transaction(session, user_id, now)
            if pending.created_at == now
            else int(previous.get("xp_gained", 0)) + max(xp_gained, 0)
        )
        pending.payload = {
            "from_level": from_level,
            "level": max(level_after, int(previous["level"])),
            "xp_gained": gained,
        }
        return
    if level_after <= level_before:
        return
    session.add(
        Celebration(
            user_id=user_id,
            kind="level_up",
            payload={
                "from_level": level_before,
                "level": level_after,
                "xp_gained": _xp_in_transaction(session, user_id, now),
            },
            created_at=now,
        )
    )


def _xp_in_transaction(session: Session, user_id: uuid.UUID, now: datetime) -> int:
    """XP asentada al usuario en esta transacción: todos sus asientos llevan el mismo `now`, así
    que incluye la de `flush` anteriores (p. ej. la XP base antes de los logros)."""
    total = session.scalar(
        select(func.coalesce(func.sum(LedgerEntry.delta), 0)).where(
            LedgerEntry.user_id == user_id,
            LedgerEntry.asset == "xp",
            LedgerEntry.created_at == now,
        )
    )
    return int(total or 0)


def next_sequence(session: Session, participation_id: uuid.UUID, reason: str) -> int:
    """Siguiente número para la clave de un asiento de ajuste (`{reason}:{id}:{n}`)."""
    count = session.scalar(
        select(func.count())
        .select_from(LedgerEntry)
        .where(LedgerEntry.participation_id == participation_id, LedgerEntry.reason == reason)
    )
    return (count or 0) + 1
