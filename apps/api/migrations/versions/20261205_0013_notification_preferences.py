"""Preferencias de avisos, horas de silencio y recordatorio de Liga (decisión #31, 2026-12-05).

- `notification_preferences`: push por categoría y horas de silencio (sin fila = todo activado).
- `activity_events.push_after`: un push nacido en horas de silencio no sale antes de las 9:00.
- Índice único parcial: un `league_reminder` por persona y semana (`payload->>'week'`).

Aditiva y reversible: las apps instaladas no usan nada de esto (el feed ignora tipos que no
conoce).

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-05
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CATEGORIES = ("social", "validations", "reminders", "ranking", "achievements", "quiet_hours")


def upgrade() -> None:
    op.create_table(
        "notification_preferences",
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        *(
            sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.true())
            for name in _CATEGORIES
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.add_column(
        "activity_events", sa.Column("push_after", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_index(
        "uq_activity_events_league_reminder",
        "activity_events",
        ["user_id", sa.text("(payload->>'week')")],
        unique=True,
        postgresql_where=sa.text("kind = 'league_reminder'"),
    )


def downgrade() -> None:
    op.drop_index("uq_activity_events_league_reminder", table_name="activity_events")
    op.drop_column("activity_events", "push_after")
    op.drop_table("notification_preferences")
