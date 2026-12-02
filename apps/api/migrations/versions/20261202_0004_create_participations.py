"""Crea participations (Fase 3: Liga y participaciones).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "participations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("challenge_id", sa.Uuid(), nullable=False),
        sa.Column("mode", sa.String(length=10), nullable=False),
        sa.Column("league_week_start", sa.Date(), nullable=True),
        sa.Column("slot", sa.SmallInteger(), nullable=True),
        sa.Column("closes_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("max_attempts", sa.SmallInteger(), nullable=False),
        sa.Column("metric_kind", sa.String(length=10), nullable=False),
        sa.Column("better", sa.String(length=10), nullable=False),
        sa.Column("best_result", sa.BigInteger(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("idempotency_key", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("mode IN ('league', 'free')", name=op.f("ck_participations_mode_valid")),
        sa.CheckConstraint(
            "(mode = 'league' AND league_week_start IS NOT NULL AND slot IS NOT NULL "
            "AND closes_at IS NOT NULL) OR (mode = 'free' AND league_week_start IS NULL "
            "AND slot IS NULL AND closes_at IS NULL)",
            name=op.f("ck_participations_league_fields_match_mode"),
        ),
        sa.CheckConstraint("slot BETWEEN 1 AND 3", name=op.f("ck_participations_slot_range")),
        sa.CheckConstraint(
            "max_attempts >= 1", name=op.f("ck_participations_max_attempts_positive")
        ),
        sa.CheckConstraint(
            "metric_kind IN ('count', 'time')", name=op.f("ck_participations_metric_kind_valid")
        ),
        sa.CheckConstraint(
            "better IN ('higher', 'lower')", name=op.f("ck_participations_better_valid")
        ),
        sa.CheckConstraint(
            "best_result >= 0", name=op.f("ck_participations_best_result_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["challenge_id"],
            ["challenges.id"],
            name=op.f("fk_participations_challenge_id_challenges"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_participations_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_participations")),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_participations_idempotency"),
        sa.UniqueConstraint(
            "user_id",
            "challenge_id",
            "league_week_start",
            name="uq_participations_league_challenge_week",
        ),
        sa.UniqueConstraint("user_id", "league_week_start", "slot", name="uq_participations_slot"),
    )
    op.create_index(
        "uq_participations_free_open",
        "participations",
        ["user_id", "challenge_id"],
        unique=True,
        postgresql_where=sa.text("mode = 'free' AND completed_at IS NULL"),
    )
    op.create_index(
        "ix_participations_user_recent",
        "participations",
        ["user_id", "created_at", "id"],
    )


def downgrade() -> None:
    op.drop_index("ix_participations_user_recent", table_name="participations")
    op.drop_index("uq_participations_free_open", table_name="participations")
    op.drop_table("participations")
