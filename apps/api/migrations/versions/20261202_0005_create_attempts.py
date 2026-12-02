"""Crea attempts (Fase 3: intentos con resultado manual provisional).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("participation_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.SmallInteger(), nullable=False),
        sa.Column("status", sa.String(length=12), nullable=False),
        sa.Column("result_value", sa.BigInteger(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("abandoned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("idempotency_key", sa.String(length=100), nullable=False),
        sa.CheckConstraint(
            "status IN ('in_progress', 'submitted', 'abandoned')",
            name=op.f("ck_attempts_status_valid"),
        ),
        sa.CheckConstraint("number >= 1", name=op.f("ck_attempts_number_positive")),
        sa.CheckConstraint("result_value >= 0", name=op.f("ck_attempts_result_non_negative")),
        sa.CheckConstraint(
            "(status = 'in_progress' AND result_value IS NULL AND submitted_at IS NULL "
            "AND abandoned_at IS NULL) OR (status = 'submitted' AND result_value IS NOT NULL "
            "AND submitted_at IS NOT NULL AND abandoned_at IS NULL) OR (status = 'abandoned' "
            "AND result_value IS NULL AND submitted_at IS NULL AND abandoned_at IS NOT NULL)",
            name=op.f("ck_attempts_fields_match_status"),
        ),
        sa.ForeignKeyConstraint(
            ["participation_id"],
            ["participations.id"],
            name=op.f("fk_attempts_participation_id_participations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attempts")),
        sa.UniqueConstraint("participation_id", "idempotency_key", name="uq_attempts_idempotency"),
        sa.UniqueConstraint("participation_id", "number", name="uq_attempts_number"),
    )
    op.create_index(
        "uq_attempts_one_in_progress",
        "attempts",
        ["participation_id"],
        unique=True,
        postgresql_where=sa.text("status = 'in_progress'"),
    )


def downgrade() -> None:
    op.drop_index("uq_attempts_one_in_progress", table_name="attempts")
    op.drop_table("attempts")
