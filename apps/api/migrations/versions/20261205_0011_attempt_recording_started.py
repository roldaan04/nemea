"""Intentos: marca del momento en que empieza la grabación (2026-12-05).

Antes de grabar, abandonar libera el intento (no cuenta); desde que se graba, cuenta como gastado.
Los intentos ya cerrados (registrados o abandonados) se dan por grabados al empezar, así que su
consumo no cambia. Los que siguen en curso quedan sin marca y se pueden liberar.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-05
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "attempts", sa.Column("recording_started_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.execute(
        "UPDATE attempts SET recording_started_at = started_at WHERE status <> 'in_progress'"
    )
    op.create_check_constraint(
        op.f("ck_attempts_submitted_needs_recording"),
        "attempts",
        "status <> 'submitted' OR recording_started_at IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_attempts_submitted_needs_recording"), "attempts", type_="check")
    op.drop_column("attempts", "recording_started_at")
