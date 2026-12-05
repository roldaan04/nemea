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
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.modules.challenges.models import Challenge
from app.modules.economy.models import ParticipationReward
from app.modules.ranking.models import ParticipationScore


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
    # Regla R9 (Fase 4): mejor resultado VALIDADO (repeticiones o milisegundos), proyección que
    # actualiza la misma transacción que valida un intento.
    best_result: Mapped[int | None] = mapped_column(BigInteger)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    challenge: Mapped[Challenge] = relationship(lazy="raise")
    attempts: Mapped[list["Attempt"]] = relationship(
        lazy="raise", order_by="Attempt.number", back_populates="participation"
    )
    # Fase 5: puntos de Liga actuales (proyección). Nulo hasta que se puntúa.
    score: Mapped[ParticipationScore | None] = relationship(lazy="raise", viewonly=True)
    # Fase 6: XP y diamantes ganados (proyección). Nulo hasta la primera validación.
    reward: Mapped[ParticipationReward | None] = relationship(lazy="raise", viewonly=True)


class Attempt(Base):
    """Intento de una participación (Fase 3: resultado manual y provisional).

    Antes de grabar (`recording_started_at` vacío), abandonar libera el intento: se borra y no
    cuenta. Desde que empieza la grabación cuenta como gastado aunque no se registre (antitrampas):
    solo puede acabar `submitted` (con resultado) o `abandoned` (sin él). Las fechas las pone el
    servidor.
    """

    __tablename__ = "attempts"
    __table_args__ = (
        CheckConstraint("status IN ('in_progress', 'submitted', 'abandoned')", name="status_valid"),
        CheckConstraint("number >= 1", name="number_positive"),
        CheckConstraint("result_value >= 0", name="result_non_negative"),
        CheckConstraint(
            "(status = 'in_progress' AND result_value IS NULL AND submitted_at IS NULL "
            "AND abandoned_at IS NULL) OR (status = 'submitted' AND result_value IS NOT NULL "
            "AND submitted_at IS NOT NULL AND abandoned_at IS NULL) OR (status = 'abandoned' "
            "AND result_value IS NULL AND submitted_at IS NULL AND abandoned_at IS NOT NULL)",
            name="fields_match_status",
        ),
        # Fase 4: un intento registrado queda en validación; solo él tiene estado de validación.
        CheckConstraint(
            "(status = 'submitted') = (validation_status IS NOT NULL)",
            name="validation_only_when_submitted",
        ),
        CheckConstraint(
            "validation_status IN ('pending', 'validated', 'rejected')",
            name="validation_status_valid",
        ),
        CheckConstraint(
            "(validation_status IS NULL OR validation_status = 'pending') AND reviewed_at IS NULL "
            "AND validated_value IS NULL AND rejection_reason IS NULL "
            "OR validation_status = 'validated' AND reviewed_at IS NOT NULL "
            "AND validated_value IS NOT NULL AND rejection_reason IS NULL "
            "OR validation_status = 'rejected' AND reviewed_at IS NOT NULL "
            "AND validated_value IS NULL AND rejection_reason IS NOT NULL",
            name="review_fields_match_validation",
        ),
        CheckConstraint("validated_value >= 0", name="validated_value_non_negative"),
        CheckConstraint(
            "status <> 'submitted' OR recording_started_at IS NOT NULL",
            name="submitted_needs_recording",
        ),
        CheckConstraint(
            "(video_path IS NULL) = (video_size_bytes IS NULL) "
            "AND (video_path IS NULL) = (video_content_type IS NULL) "
            "AND (video_path IS NULL) = (video_duration_ms IS NULL)",
            name="video_fields_together",
        ),
        CheckConstraint("video_size_bytes > 0", name="video_size_positive"),
        CheckConstraint("video_duration_ms > 0", name="video_duration_positive"),
        # Cola de revisión: intentos pendientes, los más antiguos primero.
        Index(
            "ix_attempts_review_queue",
            "submitted_at",
            "id",
            postgresql_where=text("validation_status = 'pending'"),
        ),
        UniqueConstraint("participation_id", "number", name="uq_attempts_number"),
        UniqueConstraint("participation_id", "idempotency_key", name="uq_attempts_idempotency"),
        # Como mucho un intento en curso por participación.
        Index(
            "uq_attempts_one_in_progress",
            "participation_id",
            unique=True,
            postgresql_where=text("status = 'in_progress'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    participation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participations.id", ondelete="CASCADE")
    )
    number: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(String(12))
    # Repeticiones o milisegundos (según `metric_kind` de la participación).
    result_value: Mapped[int | None] = mapped_column(BigInteger)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    abandoned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # La app lo marca justo antes de que la cámara empiece a grabar: desde ahí el intento cuenta.
    recording_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[str] = mapped_column(String(100))
    # Vídeo en el bucket privado (Fase 4): `{user_id}/{attempt_id}.{ext}`.
    video_path: Mapped[str | None] = mapped_column(String(200))
    video_content_type: Mapped[str | None] = mapped_column(String(40))
    video_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    # Duración que declara la app (Storage no la mide): la confirma el revisor al ver el vídeo.
    video_duration_ms: Mapped[int | None] = mapped_column(Integer)
    # Validación: pending → validated | rejected (definitiva).
    validation_status: Mapped[str | None] = mapped_column(String(10))
    # Resultado que acepta el revisor (puede corregir el declarado). Es el que cuenta (R9).
    validated_value: Mapped[int | None] = mapped_column(BigInteger)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL")
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(300))

    participation: Mapped[Participation] = relationship(lazy="raise", back_populates="attempts")


def attempt_status_of(attempt: Attempt, participation: Participation, now: datetime) -> str:
    """Estado efectivo del intento: uno en curso cuya Liga ya cerró está `abandoned` (ADR 0004).

    La primera escritura posterior lo persiste; hasta entonces, la lectura ya lo muestra igual.
    """
    if attempt.status == "in_progress" and state_of(participation, now) == "expired":
        return "abandoned"
    return attempt.status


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
