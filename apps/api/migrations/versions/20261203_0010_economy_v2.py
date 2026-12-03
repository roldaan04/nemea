"""Economía v2 (ADR 0009): monedas semanales en el saldo general y reparto al cerrar la semana.

- `wallets`: fuera el bonus de Liga reservado (`league_bonus_*`); entra `weekly_coins_through`.
  Los asientos `coins_league_bonus` ya escritos se quedan en el libro (inmutable) como historial.
- `participation_rewards`: `settles_at` / `settled_at`. Las recompensas anteriores ya se habían
  concedido con la v1: quedan marcadas como repartidas para que el cierre no las toque.
- `week_settlements`: semanas de Liga ya cerradas.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.drop_constraint(op.f("ck_wallets_league_bonus_non_negative"), "wallets", type_="check")
    op.drop_column("wallets", "league_bonus_coins")
    op.drop_column("wallets", "league_bonus_week")
    op.add_column("wallets", sa.Column("weekly_coins_through", sa.Date(), nullable=True))

    op.add_column("participation_rewards", sa.Column("settles_at", _TZ, nullable=True))
    op.add_column("participation_rewards", sa.Column("settled_at", _TZ, nullable=True))
    op.execute("UPDATE participation_rewards SET settled_at = updated_at")
    op.create_index(
        "ix_participation_rewards_unsettled",
        "participation_rewards",
        ["settles_at"],
        postgresql_where=sa.text("settled_at IS NULL"),
    )

    op.create_table(
        "week_settlements",
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("settled_at", _TZ, nullable=False),
        sa.Column("participations", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("week_start", name=op.f("pk_week_settlements")),
    )


def downgrade() -> None:
    op.drop_table("week_settlements")
    op.drop_index("ix_participation_rewards_unsettled", table_name="participation_rewards")
    op.drop_column("participation_rewards", "settled_at")
    op.drop_column("participation_rewards", "settles_at")

    op.drop_column("wallets", "weekly_coins_through")
    op.add_column("wallets", sa.Column("league_bonus_week", sa.Date(), nullable=True))
    op.add_column(
        "wallets",
        sa.Column("league_bonus_coins", sa.Integer(), nullable=False, server_default="0"),
    )
    op.alter_column("wallets", "league_bonus_coins", server_default=None)
    op.create_check_constraint(
        op.f("ck_wallets_league_bonus_non_negative"), "wallets", "league_bonus_coins >= 0"
    )
