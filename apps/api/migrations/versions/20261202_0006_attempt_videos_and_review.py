"""Vídeo y validación de los intentos; personal revisor (Fase 4).

Los intentos registrados en la Fase 3 (sin vídeo, solo desarrollo) pasan a `pending` y el mejor
resultado de las participaciones se vacía: desde la Fase 4 solo cuentan los intentos validados.
El downgrade lo recalcula con los intentos registrados.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-02
"""

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _attempt_columns() -> list[sa.Column[Any]]:
    """Columnas nuevas, creadas de cero en cada uso (un `Column` no se reutiliza entre tablas)."""
    return [
        sa.Column("video_path", sa.String(length=200), nullable=True),
        sa.Column("video_content_type", sa.String(length=40), nullable=True),
        sa.Column("video_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("video_duration_ms", sa.Integer(), nullable=True),
        sa.Column("validation_status", sa.String(length=10), nullable=True),
        sa.Column("validated_value", sa.BigInteger(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("rejection_reason", sa.String(length=300), nullable=True),
    ]


def upgrade() -> None:
    op.create_table(
        "staff_members",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=12), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "role IN ('validator', 'admin')", name=op.f("ck_staff_members_role_valid")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_staff_members_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_staff_members")),
    )
    for column in _attempt_columns():
        op.add_column("attempts", column)
    op.create_foreign_key(
        op.f("fk_attempts_reviewed_by_profiles"),
        "attempts",
        "profiles",
        ["reviewed_by"],
        ["id"],
        ondelete="SET NULL",
    )
    # Datos de la Fase 3 (solo desarrollo): registrados sin vídeo → pendientes de validar.
    op.execute("UPDATE attempts SET validation_status = 'pending' WHERE status = 'submitted'")
    op.execute("UPDATE participations SET best_result = NULL")
    op.create_check_constraint(
        op.f("ck_attempts_validation_only_when_submitted"),
        "attempts",
        "(status = 'submitted') = (validation_status IS NOT NULL)",
    )
    op.create_check_constraint(
        op.f("ck_attempts_validation_status_valid"),
        "attempts",
        "validation_status IN ('pending', 'validated', 'rejected')",
    )
    op.create_check_constraint(
        op.f("ck_attempts_review_fields_match_validation"),
        "attempts",
        "(validation_status IS NULL OR validation_status = 'pending') AND reviewed_at IS NULL "
        "AND validated_value IS NULL AND rejection_reason IS NULL "
        "OR validation_status = 'validated' AND reviewed_at IS NOT NULL "
        "AND validated_value IS NOT NULL AND rejection_reason IS NULL "
        "OR validation_status = 'rejected' AND reviewed_at IS NOT NULL "
        "AND validated_value IS NULL AND rejection_reason IS NOT NULL",
    )
    op.create_check_constraint(
        op.f("ck_attempts_validated_value_non_negative"), "attempts", "validated_value >= 0"
    )
    op.create_check_constraint(
        op.f("ck_attempts_video_fields_together"),
        "attempts",
        "(video_path IS NULL) = (video_size_bytes IS NULL) "
        "AND (video_path IS NULL) = (video_content_type IS NULL) "
        "AND (video_path IS NULL) = (video_duration_ms IS NULL)",
    )
    op.create_check_constraint(
        op.f("ck_attempts_video_size_positive"), "attempts", "video_size_bytes > 0"
    )
    op.create_check_constraint(
        op.f("ck_attempts_video_duration_positive"), "attempts", "video_duration_ms > 0"
    )
    op.create_index(
        "ix_attempts_review_queue",
        "attempts",
        ["submitted_at", "id"],
        postgresql_where=sa.text("validation_status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index("ix_attempts_review_queue", table_name="attempts")
    for name in (
        "video_duration_positive",
        "video_size_positive",
        "video_fields_together",
        "validated_value_non_negative",
        "review_fields_match_validation",
        "validation_status_valid",
        "validation_only_when_submitted",
    ):
        op.drop_constraint(op.f(f"ck_attempts_{name}"), "attempts", type_="check")
    op.drop_constraint(op.f("fk_attempts_reviewed_by_profiles"), "attempts", type_="foreignkey")
    for column in reversed(_attempt_columns()):
        op.drop_column("attempts", column.name)
    op.drop_table("staff_members")
    # Fase 3: el mejor resultado era el mejor intento registrado.
    op.execute(
        "UPDATE participations p SET best_result = ("
        "SELECT CASE WHEN p.better = 'higher' THEN max(a.result_value) "
        "ELSE min(a.result_value) END FROM attempts a "
        "WHERE a.participation_id = p.id AND a.status = 'submitted')"
    )
