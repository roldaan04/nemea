"""Modelo del catálogo de retos.

Los campos de contenido y competitivos son opcionales **solo en borradores**: un reto puede
existir como `draft` con solo slug y título mientras se define. El CHECK `published_complete`
garantiza en la BD que todo reto publicado o archivado está completo, incluidos calentamiento y
condiciones de seguridad.

Las cifras de negocio de cada reto (intentos, coste, diamantes) viven aquí, en la BD, y llegan
desde el seed versionado (`seed_data.py`), nunca como constantes en el código (CLAUDE.md, regla 9).
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

# Campos obligatorios en cuanto el reto deja de ser borrador.
REQUIRED_WHEN_PUBLISHED = (
    "short_description",
    "discipline",
    "difficulty",
    "max_attempts",
    "entry_cost_coins",
    "diamonds_min",
    "diamonds_max",
    "metric_kind",
    "better",
    "unit_label",
    "format",
    "scoring",
    "attempt_end",
    "rules",
    "validation",
    "technique",
    "warm_up",
    "safety",
    "image_path",
)
PUBLISHED_COMPLETE_SQL = (
    "status = 'draft' OR ("
    + " AND ".join(f"{column} IS NOT NULL" for column in REQUIRED_WHEN_PUBLISHED)
    + " AND cardinality(warm_up) > 0 AND cardinality(safety) > 0)"
)


class Challenge(Base):
    __tablename__ = "challenges"
    __table_args__ = (
        CheckConstraint(r"slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_format"),
        CheckConstraint("status IN ('draft', 'published', 'archived')", name="status_valid"),
        CheckConstraint("char_length(title) >= 1", name="title_not_empty"),
        CheckConstraint("char_length(short_description) >= 1", name="short_description_not_empty"),
        # Formato abierto (no lista cerrada): una disciplina nueva no exige migración y el móvil
        # muestra una etiqueta genérica si no la conoce. El seed valida la lista conocida.
        CheckConstraint(r"discipline ~ '^[a-z][a-z_]{1,29}$'", name="discipline_format"),
        CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name="difficulty_valid"),
        # Regla R6 (nemea-producto): cada reto define sus intentos, iguales para todos.
        CheckConstraint("max_attempts >= 1", name="max_attempts_positive"),
        CheckConstraint("entry_cost_coins >= 0", name="entry_cost_non_negative"),
        # Regla R15: mínimo para quien completa, más para los mejores.
        CheckConstraint(
            "diamonds_min >= 0 AND diamonds_max >= diamonds_min", name="diamonds_range"
        ),
        CheckConstraint("metric_kind IN ('count', 'time')", name="metric_kind_valid"),
        CheckConstraint("better IN ('higher', 'lower')", name="better_valid"),
        CheckConstraint("time_limit_seconds > 0", name="time_limit_positive"),
        CheckConstraint(
            r"image_path ~ '^[a-z0-9-]+(/[a-z0-9-]+)*\.(jpg|png|webp)$'",
            name="image_path_format",
        ),
        CheckConstraint("featured_rank >= 1", name="featured_rank_positive"),
        CheckConstraint(
            "featured_rank IS NULL OR status = 'published'", name="featured_only_published"
        ),
        CheckConstraint(PUBLISHED_COMPLETE_SQL, name="published_complete"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Identificador público estable (enlaces profundos): no cambia aunque cambie el título.
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    status: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(60))
    short_description: Mapped[str | None] = mapped_column(String(140))
    discipline: Mapped[str | None] = mapped_column(String(30))
    difficulty: Mapped[str | None] = mapped_column(String(10))
    # Decisión #22 / regla R1b: solo los elegibles se pueden jugar como Liga.
    league_eligible: Mapped[bool] = mapped_column(default=False, server_default="false")
    max_attempts: Mapped[int | None] = mapped_column(SmallInteger)
    entry_cost_coins: Mapped[int | None] = mapped_column(Integer)
    diamonds_min: Mapped[int | None] = mapped_column(Integer)
    diamonds_max: Mapped[int | None] = mapped_column(Integer)
    # Los resultados de tipo `time` se guardarán en milisegundos (Fase 3), nunca como float.
    metric_kind: Mapped[str | None] = mapped_column(String(10))
    better: Mapped[str | None] = mapped_column(String(10))
    unit_label: Mapped[str | None] = mapped_column(String(30))
    time_limit_seconds: Mapped[int | None] = mapped_column(SmallInteger)
    format: Mapped[str | None] = mapped_column(Text)
    # Qué cuenta como repetición o resultado válido.
    scoring: Mapped[str | None] = mapped_column(Text)
    attempt_end: Mapped[str | None] = mapped_column(Text)
    rules: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    validation: Mapped[str | None] = mapped_column(Text)
    technique: Mapped[str | None] = mapped_column(Text)
    warm_up: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    safety: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    # Ruta dentro del bucket público `challenge-media` (la URL completa la compone la API).
    image_path: Mapped[str | None] = mapped_column(String(200))
    # Destacados editoriales de Inicio (1 = primero). Único: no hay dos en la misma posición.
    featured_rank: Mapped[int | None] = mapped_column(SmallInteger, unique=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
