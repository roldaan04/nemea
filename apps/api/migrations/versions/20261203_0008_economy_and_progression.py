"""Economía y progresión (Fase 6): monederos, recompensas, récords, logros y celebraciones.

- `ledger_entries` pasa a admitir monedas, bonus de Liga, diamantes y XP (`season_id` y
  `participation_id` opcionales, `week_start` nuevo). El trigger de inmutabilidad compara con
  `IS NOT DISTINCT FROM` para que los nulos no impidan anonimizar.
- Cada perfil existente recibe su monedero y sus monedas de bienvenida con su asiento.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

WELCOME_COINS = 500  # ECONOMY_V1.welcome_coins en el momento de la migración

_IMMUTABLE_FUNCTION = """
CREATE OR REPLACE FUNCTION ledger_entries_immutable() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'ledger_entries es inmutable: no se borran asientos';
    END IF;
    IF NEW.user_id IS NULL AND OLD.user_id IS NOT NULL
       AND NEW.id = OLD.id AND NEW.asset = OLD.asset AND NEW.delta = OLD.delta
       AND NEW.season_id IS NOT DISTINCT FROM OLD.season_id AND NEW.reason = OLD.reason
       AND NEW.participation_id IS NOT DISTINCT FROM OLD.participation_id
       AND NEW.week_start IS NOT DISTINCT FROM OLD.week_start
       AND NEW.idempotency_key = OLD.idempotency_key AND NEW.created_at = OLD.created_at THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'ledger_entries es inmutable: solo se puede anonimizar user_id';
END;
$$ LANGUAGE plpgsql;
"""

_PREVIOUS_FUNCTION = """
CREATE OR REPLACE FUNCTION ledger_entries_immutable() RETURNS trigger AS $$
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

_ASSETS = "'ranking_points', 'coins', 'coins_league_bonus', 'diamonds', 'xp'"


def upgrade() -> None:
    _extend_ledger()
    _create_wallets()
    _create_rewards_and_records()
    _create_achievements_and_celebrations()
    _backfill_wallets()


def downgrade() -> None:
    op.drop_index("ix_celebrations_user_unseen", table_name="celebrations")
    op.drop_table("celebrations")
    op.drop_table("user_achievements")
    op.drop_table("personal_records")
    op.drop_table("participation_rewards")
    op.drop_table("wallets")
    # Los asientos de economía no caben en el esquema anterior. El trigger impide borrarlos fila
    # a fila; TRUNCATE no dispara triggers de fila, así que se desactiva el trigger un momento.
    op.execute("ALTER TABLE ledger_entries DISABLE TRIGGER ledger_entries_immutable")
    op.execute("DELETE FROM ledger_entries WHERE asset <> 'ranking_points'")
    op.execute("ALTER TABLE ledger_entries ENABLE TRIGGER ledger_entries_immutable")
    op.execute(_PREVIOUS_FUNCTION)
    op.drop_constraint(
        op.f("ck_ledger_entries_league_bonus_has_week"), "ledger_entries", type_="check"
    )
    op.drop_constraint(
        op.f("ck_ledger_entries_ranking_points_have_season"), "ledger_entries", type_="check"
    )
    op.drop_constraint(op.f("ck_ledger_entries_asset_valid"), "ledger_entries", type_="check")
    op.create_check_constraint(
        op.f("ck_ledger_entries_asset_valid"), "ledger_entries", "asset IN ('ranking_points')"
    )
    op.drop_column("ledger_entries", "week_start")
    op.alter_column("ledger_entries", "participation_id", nullable=False)
    op.alter_column("ledger_entries", "season_id", nullable=False)


def _extend_ledger() -> None:
    op.alter_column("ledger_entries", "season_id", nullable=True)
    op.alter_column("ledger_entries", "participation_id", nullable=True)
    op.add_column("ledger_entries", sa.Column("week_start", sa.Date(), nullable=True))
    op.drop_constraint(op.f("ck_ledger_entries_asset_valid"), "ledger_entries", type_="check")
    op.create_check_constraint(
        op.f("ck_ledger_entries_asset_valid"), "ledger_entries", f"asset IN ({_ASSETS})"
    )
    op.create_check_constraint(
        op.f("ck_ledger_entries_ranking_points_have_season"),
        "ledger_entries",
        "asset <> 'ranking_points' OR (season_id IS NOT NULL AND participation_id IS NOT NULL)",
    )
    op.create_check_constraint(
        op.f("ck_ledger_entries_league_bonus_has_week"),
        "ledger_entries",
        "asset <> 'coins_league_bonus' OR week_start IS NOT NULL",
    )
    op.execute(_IMMUTABLE_FUNCTION)


def _create_wallets() -> None:
    op.create_table(
        "wallets",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("coins", sa.Integer(), nullable=False),
        sa.Column("diamonds", sa.Integer(), nullable=False),
        sa.Column("xp", sa.Integer(), nullable=False),
        sa.Column("league_bonus_week", sa.Date(), nullable=True),
        sa.Column("league_bonus_coins", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("coins >= 0", name=op.f("ck_wallets_coins_non_negative")),
        sa.CheckConstraint("diamonds >= 0", name=op.f("ck_wallets_diamonds_non_negative")),
        sa.CheckConstraint("xp >= 0", name=op.f("ck_wallets_xp_non_negative")),
        sa.CheckConstraint(
            "league_bonus_coins >= 0", name=op.f("ck_wallets_league_bonus_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_wallets_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_wallets")),
    )


def _create_rewards_and_records() -> None:
    op.create_table(
        "participation_rewards",
        sa.Column("participation_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("xp_base", sa.Integer(), nullable=False),
        sa.Column("xp_position", sa.Integer(), nullable=False),
        sa.Column("diamonds", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "xp_base >= 0 AND xp_position >= 0",
            name=op.f("ck_participation_rewards_xp_non_negative"),
        ),
        sa.CheckConstraint(
            "diamonds >= 0", name=op.f("ck_participation_rewards_diamonds_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["participation_id"],
            ["participations.id"],
            name=op.f("fk_participation_rewards_participation_id_participations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_participation_rewards_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("participation_id", name=op.f("pk_participation_rewards")),
    )
    op.create_table(
        "personal_records",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("challenge_id", sa.Uuid(), nullable=False),
        sa.Column("best_value", sa.BigInteger(), nullable=False),
        sa.Column("participation_id", sa.Uuid(), nullable=False),
        sa.Column("achieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["challenge_id"],
            ["challenges.id"],
            name=op.f("fk_personal_records_challenge_id_challenges"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["participation_id"],
            ["participations.id"],
            name=op.f("fk_personal_records_participation_id_participations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_personal_records_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "challenge_id", name=op.f("pk_personal_records")),
    )


def _create_achievements_and_celebrations() -> None:
    op.create_table(
        "user_achievements",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("achievement_key", sa.String(length=40), nullable=False),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_user_achievements_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "achievement_key", name=op.f("pk_user_achievements")),
    )
    op.create_table(
        "celebrations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('record', 'achievement', 'level_up', 'season_end')",
            name=op.f("ck_celebrations_kind_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_celebrations_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_celebrations")),
    )
    op.create_index(
        "ix_celebrations_user_unseen", "celebrations", ["user_id", "seen_at", "created_at"]
    )


def _backfill_wallets() -> None:
    welcome = {"welcome": WELCOME_COINS}
    op.execute(
        sa.text(
            "INSERT INTO ledger_entries (id, user_id, asset, delta, reason, idempotency_key) "
            "SELECT gen_random_uuid(), id, 'coins', :welcome, 'welcome', 'welcome:' || id "
            "FROM profiles"
        ).bindparams(**welcome)
    )
    op.execute(
        sa.text(
            "INSERT INTO wallets (user_id, coins, diamonds, xp, league_bonus_coins) "
            "SELECT id, :welcome, 0, 0, 0 FROM profiles"
        ).bindparams(**welcome)
    )
