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
    text,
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
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    coins: Mapped[int] = mapped_column(Integer, default=0)
    diamonds: Mapped[int] = mapped_column(Integer, default=0)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    # Última semana de Liga (lunes) con sus monedas semanales abonadas (R11, economy-v2). Nulo:
    # ninguna aún; se abonan desde la semana en que se creó el perfil.
    weekly_coins_through: Mapped[date | None] = mapped_column(Date)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ParticipationReward(Base):
    """XP y diamantes ganados por una participación (proyección de sus asientos)."""

    __tablename__ = "participation_rewards"
    __table_args__ = (
        CheckConstraint("xp_base >= 0 AND xp_position >= 0", name="xp_non_negative"),
        CheckConstraint("diamonds >= 0", name="diamonds_non_negative"),
        Index(
            "ix_participation_rewards_unsettled",
            "settles_at",
            postgresql_where=text("settled_at IS NULL"),
        ),
    )

    participation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    xp_base: Mapped[int] = mapped_column(Integer, default=0)
    xp_position: Mapped[int] = mapped_column(Integer, default=0)
    diamonds: Mapped[int] = mapped_column(Integer, default=0)
    # Cierre de la semana de la participación (economy-v2): diamantes y XP de puesto se reparten
    # entonces (`settled_at`). Después solo pueden subir.
    settles_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WeekSettlement(Base):
    """Semana de Liga ya cerrada: sus diamantes y XP de puesto están repartidos (economy-v2)."""

    __tablename__ = "week_settlements"

    week_start: Mapped[date] = mapped_column(Date, primary_key=True)
    settled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    participations: Mapped[int] = mapped_column(Integer)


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
