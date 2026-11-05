"""Crea challenges (Fase 2: catálogo de retos).

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Copia literal del modelo en el momento de esta migración: las migraciones no importan código
# de la app (si el modelo cambia, esta revisión debe seguir describiendo el esquema de entonces).
_PUBLISHED_COMPLETE = (
    "status = 'draft' OR (short_description IS NOT NULL AND discipline IS NOT NULL "
    "AND difficulty IS NOT NULL AND max_attempts IS NOT NULL AND entry_cost_coins IS NOT NULL "
    "AND diamonds_min IS NOT NULL AND diamonds_max IS NOT NULL AND metric_kind IS NOT NULL "
    "AND better IS NOT NULL AND unit_label IS NOT NULL AND format IS NOT NULL "
    "AND scoring IS NOT NULL AND attempt_end IS NOT NULL AND rules IS NOT NULL "
    "AND validation IS NOT NULL AND technique IS NOT NULL AND warm_up IS NOT NULL "
    "AND safety IS NOT NULL AND image_path IS NOT NULL "
    "AND cardinality(warm_up) > 0 AND cardinality(safety) > 0)"
)


def upgrade() -> None:
    op.create_table(
        "challenges",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=60), nullable=False),
        sa.Column("short_description", sa.String(length=140), nullable=True),
        sa.Column("discipline", sa.String(length=30), nullable=True),
        sa.Column("difficulty", sa.String(length=10), nullable=True),
        sa.Column("league_eligible", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("max_attempts", sa.SmallInteger(), nullable=True),
        sa.Column("entry_cost_coins", sa.Integer(), nullable=True),
        sa.Column("diamonds_min", sa.Integer(), nullable=True),
        sa.Column("diamonds_max", sa.Integer(), nullable=True),
        sa.Column("metric_kind", sa.String(length=10), nullable=True),
        sa.Column("better", sa.String(length=10), nullable=True),
        sa.Column("unit_label", sa.String(length=30), nullable=True),
        sa.Column("time_limit_seconds", sa.SmallInteger(), nullable=True),
        sa.Column("format", sa.Text(), nullable=True),
        sa.Column("scoring", sa.Text(), nullable=True),
        sa.Column("attempt_end", sa.Text(), nullable=True),
        sa.Column("rules", sa.ARRAY(sa.Text()), nullable=True),
        sa.Column("validation", sa.Text(), nullable=True),
        sa.Column("technique", sa.Text(), nullable=True),
        sa.Column("warm_up", sa.ARRAY(sa.Text()), nullable=True),
        sa.Column("safety", sa.ARRAY(sa.Text()), nullable=True),
        sa.Column("image_path", sa.String(length=200), nullable=True),
        sa.Column("featured_rank", sa.SmallInteger(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            r"slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_challenges_slug_format")
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'archived')", name=op.f("ck_challenges_status_valid")
        ),
        sa.CheckConstraint("char_length(title) >= 1", name=op.f("ck_challenges_title_not_empty")),
        sa.CheckConstraint(
            "char_length(short_description) >= 1",
            name=op.f("ck_challenges_short_description_not_empty"),
        ),
        sa.CheckConstraint(
            r"discipline ~ '^[a-z][a-z_]{1,29}$'", name=op.f("ck_challenges_discipline_format")
        ),
        sa.CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard')",
            name=op.f("ck_challenges_difficulty_valid"),
        ),
        sa.CheckConstraint("max_attempts >= 1", name=op.f("ck_challenges_max_attempts_positive")),
        sa.CheckConstraint(
            "entry_cost_coins >= 0", name=op.f("ck_challenges_entry_cost_non_negative")
        ),
        sa.CheckConstraint(
            "diamonds_min >= 0 AND diamonds_max >= diamonds_min",
            name=op.f("ck_challenges_diamonds_range"),
        ),
        sa.CheckConstraint(
            "metric_kind IN ('count', 'time')", name=op.f("ck_challenges_metric_kind_valid")
        ),
        sa.CheckConstraint(
            "better IN ('higher', 'lower')", name=op.f("ck_challenges_better_valid")
        ),
        sa.CheckConstraint(
            "time_limit_seconds > 0", name=op.f("ck_challenges_time_limit_positive")
        ),
        sa.CheckConstraint(
            r"image_path ~ '^[a-z0-9-]+(/[a-z0-9-]+)*\.(jpg|png|webp)$'",
            name=op.f("ck_challenges_image_path_format"),
        ),
        sa.CheckConstraint("featured_rank >= 1", name=op.f("ck_challenges_featured_rank_positive")),
        sa.CheckConstraint(
            "featured_rank IS NULL OR status = 'published'",
            name=op.f("ck_challenges_featured_only_published"),
        ),
        sa.CheckConstraint(_PUBLISHED_COMPLETE, name=op.f("ck_challenges_published_complete")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_challenges")),
        sa.UniqueConstraint("featured_rank", name=op.f("uq_challenges_featured_rank")),
        sa.UniqueConstraint("slug", name=op.f("uq_challenges_slug")),
    )


def downgrade() -> None:
    op.drop_table("challenges")
