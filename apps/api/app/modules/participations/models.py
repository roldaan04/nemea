"""Participaciones en retos (Liga o Libre).

Las invariantes viven en la BD, no solo en el código:
- R1: `mode` se fija al crear (no hay endpoint que lo cambie).
- R2: un hueco `(usuario, semana, slot)` no se ocupa dos veces; `slot` entre 1 y 3.
- Un reto no se usa dos veces como Liga en la misma semana.
- #10: una sola participación Libre abierta por reto y usuario (índice único parcial).
- ADR 0003 §7: `max_attempts`, `metric_kind` y `better` son una copia del reto al crearla.

Estado (ADR 0004): no hay columna de estado. Se deriva de `completed_at` y `closes_at`, así que
lectura y filtros nunca se contradicen (ver `state_of`).
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.modules.challenges.models import Challenge


class Participation(Base):
    __tablename__ = "participations"
    __table_args__ = (
        CheckConstraint("mode IN ('league', 'free')", name="mode_valid"),
        CheckConstraint(
            "(mode = 'league' AND league_week_start IS NOT NULL AND slot IS NOT NULL "
            "AND closes_at IS NOT NULL) OR (mode = 'free' AND league_week_start IS NULL "
            "AND slot IS NULL AND closes_at IS NULL)",
            name="league_fields_match_mode",
        ),
        # Regla R2: 3 huecos de Liga por semana.
        CheckConstraint("slot BETWEEN 1 AND 3", name="slot_range"),
        CheckConstraint("max_attempts >= 1", name="max_attempts_positive"),
        CheckConstraint("metric_kind IN ('count', 'time')", name="metric_kind_valid"),
        CheckConstraint("better IN ('higher', 'lower')", name="better_valid"),
        CheckConstraint("best_result >= 0", name="best_result_non_negative"),
        UniqueConstraint("user_id", "league_week_start", "slot", name="uq_participations_slot"),
        UniqueConstraint(
            "user_id",
            "challenge_id",
            "league_week_start",
            name="uq_participations_league_challenge_week",
        ),
        UniqueConstraint("user_id", "idempotency_key", name="uq_participations_idempotency"),
        # Decisión #10: una sola participación Libre abierta por reto y usuario.
        Index(
            "uq_participations_free_open",
            "user_id",
            "challenge_id",
            unique=True,
            postgresql_where=text("mode = 'free' AND completed_at IS NULL"),
        ),
        # «Mis retos»: participaciones del usuario, las más recientes primero.
        Index("ix_participations_user_recent", "user_id", "created_at", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Borrar la cuenta (perfil) borra sus participaciones (ADR 0002 §5).
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    # Un reto con historial no se puede borrar: se archiva.
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("challenges.id", ondelete="RESTRICT")
    )
    mode: Mapped[str] = mapped_column(String(10))
    league_week_start: Mapped[date | None] = mapped_column(Date)
    slot: Mapped[int | None] = mapped_column(SmallInteger)
    # Fin de la semana de Liga (UTC). Nulo en Libres, que no caducan.
    closes_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    max_attempts: Mapped[int] = mapped_column(SmallInteger)
    metric_kind: Mapped[str] = mapped_column(String(10))
    better: Mapped[str] = mapped_column(String(10))
    # Regla R9: mejor resultado registrado (repeticiones o milisegundos), proyección de intentos.
    best_result: Mapped[int | None] = mapped_column(BigInteger)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    challenge: Mapped[Challenge] = relationship(lazy="raise")


def state_of(participation: Participation, now: datetime) -> str:
    """Estado efectivo (ADR 0004): `completed`, `expired` o `active`.

    - `completed`: todos los intentos se usaron (`completed_at` lo fija la misma transacción que
      resuelve el último intento).
    - `expired`: Liga cuya semana terminó sin agotar los intentos.
    - `active`: el resto.
    """
    if participation.completed_at is not None:
        return "completed"
    if participation.closes_at is not None and now >= participation.closes_at:
        return "expired"
    return "active"
