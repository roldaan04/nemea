"""Temporadas, puntos de Liga, libro inmutable y clasificaciones (Fase 5).

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Libro inmutable: nada de UPDATE ni DELETE, salvo anonimizar `user_id` (FK ON DELETE SET NULL al
# borrar la cuenta). TRUNCATE no dispara triggers de fila (solo se usa en tests).
_IMMUTABLE_FUNCTION = """
CREATE FUNCTION ledger_entries_immutable() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'ledger_entries es inmutable: no se borran asientos';
    END IF;
    IF NEW.user_id IS NULL AND OLD.user_id IS NOT NULL
       AND NEW.id = OLD.id AND NEW.asset = OLD.asset AND NEW.delta = OLD.delta
       AND NEW.season_id = OLD.season_id AND NEW.reason = OLD.reason
       AND NEW.participation_id = OLD.participation_id
       AND NEW.idempotency_key = OLD.idempotency_key AND NEW.created_at = OLD.created_at THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'ledger_entries es inmutable: solo se puede anonimizar user_id';
END;
$$ LANGUAGE plpgsql;
"""


def upgrade() -> None:
    op.create_table(
        "seasons",
        sa.Column("id", sa.String(length=7), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("freezes_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(r"id ~ '^\d{4}-(0[1-9]|1[0-2])$'", name=op.f("ck_seasons_id_format")),
        sa.CheckConstraint(
            "starts_at < ends_at AND ends_at < freezes_at", name=op.f("ck_seasons_dates_ordered")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_seasons")),
    )
    op.create_table(
        "participation_scores",
        sa.Column("participation_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("season_id", sa.String(length=7), nullable=False),
        sa.Column("challenge_id", sa.Uuid(), nullable=False),
        sa.Column("league_week_start", sa.Date(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("field_size", sa.Integer(), nullable=False),
        sa.Column("table_version", sa.String(length=20), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("points > 0", name=op.f("ck_participation_scores_points_positive")),
        sa.CheckConstraint(
            "rank >= 1 AND rank <= field_size",
            name=op.f("ck_participation_scores_rank_within_field"),
        ),
        sa.ForeignKeyConstraint(
            ["challenge_id"],
            ["challenges.id"],
            name=op.f("fk_participation_scores_challenge_id_challenges"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["participation_id"],
            ["participations.id"],
            name=op.f("fk_participation_scores_participation_id_participations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["seasons.id"],
            name=op.f("fk_participation_scores_season_id_seasons"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_participation_scores_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("participation_id", name=op.f("pk_participation_scores")),
    )
    op.create_index(
        "ix_participation_scores_season_user", "participation_scores", ["season_id", "user_id"]
    )
    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("asset", sa.String(length=20), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.String(length=7), nullable=False),
        sa.Column("reason", sa.String(length=40), nullable=False),
        sa.Column("participation_id", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=120), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "asset IN ('ranking_points')", name=op.f("ck_ledger_entries_asset_valid")
        ),
        sa.CheckConstraint("delta <> 0", name=op.f("ck_ledger_entries_delta_not_zero")),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["seasons.id"],
            name=op.f("fk_ledger_entries_season_id_seasons"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_ledger_entries_user_id_profiles"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ledger_entries")),
        sa.UniqueConstraint("idempotency_key", name="uq_ledger_entries_idempotency_key"),
    )
    op.create_index("ix_ledger_entries_user_season", "ledger_entries", ["user_id", "season_id"])
    op.execute(_IMMUTABLE_FUNCTION)
    op.execute(
        "CREATE TRIGGER ledger_entries_immutable BEFORE UPDATE OR DELETE ON ledger_entries "
        "FOR EACH ROW EXECUTE FUNCTION ledger_entries_immutable()"
    )
    op.create_table(
        "season_standings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("season_id", sa.String(length=7), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("participations", sa.Integer(), nullable=False),
        sa.CheckConstraint("rank >= 1", name=op.f("ck_season_standings_rank_positive")),
        sa.CheckConstraint("points > 0", name=op.f("ck_season_standings_points_positive")),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["seasons.id"],
            name=op.f("fk_season_standings_season_id_seasons"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_season_standings_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_season_standings")),
        sa.UniqueConstraint("season_id", "user_id", name="uq_season_standings_user"),
    )
    op.create_index("ix_season_standings_rank", "season_standings", ["season_id", "rank"])


def downgrade() -> None:
    op.drop_index("ix_season_standings_rank", table_name="season_standings")
    op.drop_table("season_standings")
    op.execute("DROP TRIGGER ledger_entries_immutable ON ledger_entries")
    op.execute("DROP FUNCTION ledger_entries_immutable()")
    op.drop_index("ix_ledger_entries_user_season", table_name="ledger_entries")
    op.drop_table("ledger_entries")
    op.drop_index("ix_participation_scores_season_user", table_name="participation_scores")
    op.drop_table("participation_scores")
    op.drop_table("seasons")
