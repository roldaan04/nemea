"""Temporadas, puntos de Liga, libro de movimientos y clasificaciones congeladas (Fase 5).

- `LedgerEntry`: libro **inmutable** de puntos de ranking y, desde la Fase 6, de monedas, bonus de
  Liga, diamantes y XP (CLAUDE.md, regla 4). Un trigger de la BD impide modificar o borrar
  asientos; solo admite anonimizarlos (`user_id` a NULL al borrar la cuenta, RGPD).
- `ParticipationScore`: proyección de los puntos actuales de cada participación de Liga
  puntuada. Se actualiza en la misma transacción que el asiento.
- `SeasonStanding`: clasificación final de una temporada cerrada (se escribe una vez).
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

LEDGER_ASSETS = ("ranking_points", "coins", "coins_league_bonus", "diamonds", "xp")
_ASSETS_SQL = ", ".join(f"'{asset}'" for asset in LEDGER_ASSETS)


class Season(Base):
    __tablename__ = "seasons"
    __table_args__ = (
        CheckConstraint(r"id ~ '^\d{4}-(0[1-9]|1[0-2])$'", name="id_format"),
        CheckConstraint("starts_at < ends_at AND ends_at < freezes_at", name="dates_ordered"),
    )

    # «AAAA-MM»: mes natural en la zona de negocio.
    id: Mapped[str] = mapped_column(String(7), primary_key=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    freezes_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ParticipationScore(Base):
    __tablename__ = "participation_scores"
    __table_args__ = (
        CheckConstraint("points > 0", name="points_positive"),
        CheckConstraint("rank >= 1 AND rank <= field_size", name="rank_within_field"),
        Index("ix_participation_scores_season_user", "season_id", "user_id"),
    )

    participation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    season_id: Mapped[str] = mapped_column(ForeignKey("seasons.id", ondelete="RESTRICT"))
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("challenges.id", ondelete="RESTRICT")
    )
    league_week_start: Mapped[date] = mapped_column(Date)
    points: Mapped[int] = mapped_column(Integer)
    rank: Mapped[int] = mapped_column(Integer)
    field_size: Mapped[int] = mapped_column(Integer)
    table_version: Mapped[str] = mapped_column(String(20))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint(f"asset IN ({_ASSETS_SQL})", name="asset_valid"),
        CheckConstraint("delta <> 0", name="delta_not_zero"),
        CheckConstraint(
            "asset <> 'ranking_points' OR (season_id IS NOT NULL AND participation_id IS NOT NULL)",
            name="ranking_points_have_season",
        ),
        CheckConstraint(
            "asset <> 'coins_league_bonus' OR week_start IS NOT NULL",
            name="league_bonus_has_week",
        ),
        UniqueConstraint("idempotency_key", name="uq_ledger_entries_idempotency_key"),
        Index("ix_ledger_entries_user_season", "user_id", "season_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # NULL tras borrar la cuenta: el asiento se conserva anonimizado (libro inmutable).
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL")
    )
    asset: Mapped[str] = mapped_column(String(20))
    delta: Mapped[int] = mapped_column(Integer)
    season_id: Mapped[str | None] = mapped_column(ForeignKey("seasons.id", ondelete="RESTRICT"))
    reason: Mapped[str] = mapped_column(String(40))
    # Referencia sin FK: la participación puede borrarse con la cuenta y el asiento debe quedar.
    participation_id: Mapped[uuid.UUID | None] = mapped_column()
    # Semana de Liga del bonus reservado (`coins_league_bonus`, R11).
    week_start: Mapped[date | None] = mapped_column(Date)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SeasonStanding(Base):
    __tablename__ = "season_standings"
    __table_args__ = (
        CheckConstraint("rank >= 1", name="rank_positive"),
        CheckConstraint("points > 0", name="points_positive"),
        UniqueConstraint("season_id", "user_id", name="uq_season_standings_user"),
        Index("ix_season_standings_rank", "season_id", "rank"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    season_id: Mapped[str] = mapped_column(ForeignKey("seasons.id", ondelete="RESTRICT"))
    # Borrar la cuenta borra su fila: el historial no muestra a quien ya no existe (RGPD).
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    rank: Mapped[int] = mapped_column(Integer)
    points: Mapped[int] = mapped_column(Integer)
    participations: Mapped[int] = mapped_column(Integer)
