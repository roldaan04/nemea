"""Monedero, recompensas por participación, récords, logros y celebraciones (Fase 6, ADR 0007).

Los movimientos van al libro inmutable `ledger_entries` (`app.modules.ranking.models.LedgerEntry`);
estas tablas son proyecciones que se actualizan en la misma transacción que el asiento.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

CELEBRATION_KINDS = ("record", "achievement", "level_up", "season_end")


class Wallet(Base):
    """Saldos actuales del usuario. Suma de sus asientos por activo (proyección)."""

    __tablename__ = "wallets"
    __table_args__ = (
        CheckConstraint("coins >= 0", name="coins_non_negative"),
        CheckConstraint("diamonds >= 0", name="diamonds_non_negative"),
        CheckConstraint("xp >= 0", name="xp_non_negative"),
        CheckConstraint("league_bonus_coins >= 0", name="league_bonus_non_negative"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    coins: Mapped[int] = mapped_column(Integer, default=0)
    diamonds: Mapped[int] = mapped_column(Integer, default=0)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    # Bonus de Liga de la semana `league_bonus_week` (R11). Otra semana = bonus caducado.
    league_bonus_week: Mapped[date | None] = mapped_column(Date)
    league_bonus_coins: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ParticipationReward(Base):
    """XP y diamantes ganados por una participación (proyección de sus asientos)."""

    __tablename__ = "participation_rewards"
    __table_args__ = (
        CheckConstraint("xp_base >= 0 AND xp_position >= 0", name="xp_non_negative"),
        CheckConstraint("diamonds >= 0", name="diamonds_non_negative"),
    )

    participation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    xp_base: Mapped[int] = mapped_column(Integer, default=0)
    xp_position: Mapped[int] = mapped_column(Integer, default=0)
    diamonds: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PersonalRecord(Base):
    """Mejor resultado validado del usuario en un reto, en Liga o Libre (R24, decisión #10)."""

    __tablename__ = "personal_records"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("challenges.id", ondelete="RESTRICT"), primary_key=True
    )
    best_value: Mapped[int] = mapped_column(BigInteger)
    participation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participations.id", ondelete="CASCADE")
    )
    achieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class UserAchievement(Base):
    """Logro desbloqueado (R25). Se gana una vez y no se pierde."""

    __tablename__ = "user_achievements"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    achievement_key: Mapped[str] = mapped_column(String(40), primary_key=True)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Celebration(Base):
    """Momento a celebrar en la app (récord, logro, subida de nivel, fin de temporada)."""

    __tablename__ = "celebrations"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('record', 'achievement', 'level_up', 'season_end')", name="kind_valid"
        ),
        Index("ix_celebrations_user_unseen", "user_id", "seen_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(20))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
