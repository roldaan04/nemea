"""Asientos de monedas, bonus de Liga, diamantes y XP con su saldo (CLAUDE.md, regla 4).

`Ledger` acumula los asientos de una transacción y `flush` los escribe juntos:

1. Inserta cada asiento con su clave idempotente (`ON CONFLICT DO NOTHING`). Un asiento que ya
   existía no vuelve a sumar: reintentos y dobles toques no duplican nada.
2. Suma al monedero (`wallets`) solo lo realmente insertado, **en orden de `user_id`**. Toda
   transacción que toca monederos lo hace al final y en el mismo orden, así que dos
   transacciones nunca se esperan en ciclo (sin interbloqueos), aunque una toque monederos de
   varios jugadores (recálculo de un grupo, cierre de temporada).
3. Si la XP cruza un umbral de nivel, deja una celebración `level_up` (R23).

Nunca hace commit: va en la transacción de quien lo usa.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime

from sqlalchemy import case, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.economy.levels import level_for
from app.modules.economy.models import Celebration, Wallet
from app.modules.ranking.models import LedgerEntry

WALLET_ASSETS = ("coins", "diamonds", "xp")
LEAGUE_BONUS_ASSET = "coins_league_bonus"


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
    bonus_entries = [e for e in entries if e.asset == LEAGUE_BONUS_ASSET]
    if bonus_entries:
        week = bonus_entries[-1].week_start
        delta = sum(e.delta for e in bonus_entries if e.week_start == week)
        # Otra semana: el bonus anterior caducó (R11) y se empieza de cero.
        values["league_bonus_coins"] = case(
            (Wallet.league_bonus_week == week, Wallet.league_bonus_coins + delta), else_=delta
        )
        values["league_bonus_week"] = week
    if not values:
        return
    values["updated_at"] = now
    xp_after = session.scalar(
        update(Wallet).where(Wallet.user_id == user_id).values(**values).returning(Wallet.xp)
    )
    if xp_after is None:
        raise LookupError(f"Monedero inexistente: {user_id}")
    xp_before = xp_after - totals["xp"]
    if level_for(xp_after) > level_for(xp_before):
        session.add(
            Celebration(
                user_id=user_id,
                kind="level_up",
                payload={"level": level_for(xp_after)},
                created_at=now,
            )
        )


def next_sequence(session: Session, participation_id: uuid.UUID, reason: str) -> int:
    """Siguiente número para la clave de un asiento de ajuste (`{reason}:{id}:{n}`)."""
    count = session.scalar(
        select(func.count())
        .select_from(LedgerEntry)
        .where(LedgerEntry.participation_id == participation_id, LedgerEntry.reason == reason)
    )
    return (count or 0) + 1
