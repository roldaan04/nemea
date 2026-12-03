"""Social y avisos (Fase 7): amistades, bloqueos, invitaciones, grupos, feed y push.

Solo tablas nuevas: no toca datos existentes. Todas las FK a `profiles` en cascada (borrar la
cuenta borra su rastro social); el autor de un aviso queda a NULL.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TZ = sa.DateTime(timezone=True)


def _profile_fk(column: str, table: str, *, ondelete: str = "CASCADE") -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        ["profiles.id"],
        name=op.f(f"fk_{table}_{column}_profiles"),
        ondelete=ondelete,
    )


def upgrade() -> None:
    _create_friendships_and_blocks()
    _create_groups()
    _create_notifications()


def downgrade() -> None:
    op.drop_index(op.f("ix_push_tokens_user_id"), table_name="push_tokens")
    op.drop_table("push_tokens")
    op.drop_index(
        "ix_activity_events_push_pending",
        table_name="activity_events",
        postgresql_where=sa.text("push_status = 'pending'"),
    )
    op.drop_index("ix_activity_events_feed", table_name="activity_events")
    op.drop_table("activity_events")
    op.drop_index(op.f("ix_group_members_user_id"), table_name="group_members")
    op.drop_table("group_members")
    op.drop_index(op.f("ix_groups_owner_id"), table_name="groups")
    op.drop_table("groups")
    op.drop_table("friend_invites")
    op.drop_index(op.f("ix_user_blocks_blocked_id"), table_name="user_blocks")
    op.drop_table("user_blocks")
    op.drop_index("ix_friendships_user_high", table_name="friendships")
    op.drop_table("friendships")


def _create_friendships_and_blocks() -> None:
    op.create_table(
        "friendships",
        sa.Column("user_low", sa.Uuid(), nullable=False),
        sa.Column("user_high", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", _TZ, nullable=False),
        sa.Column("accepted_at", _TZ, nullable=True),
        sa.CheckConstraint("user_low < user_high", name=op.f("ck_friendships_ordered_pair")),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted')", name=op.f("ck_friendships_status_valid")
        ),
        sa.CheckConstraint(
            "requested_by IN (user_low, user_high)", name=op.f("ck_friendships_requester_in_pair")
        ),
        _profile_fk("user_low", "friendships"),
        _profile_fk("user_high", "friendships"),
        sa.PrimaryKeyConstraint("user_low", "user_high", name=op.f("pk_friendships")),
    )
    op.create_index("ix_friendships_user_high", "friendships", ["user_high"])
    op.create_table(
        "user_blocks",
        sa.Column("blocker_id", sa.Uuid(), nullable=False),
        sa.Column("blocked_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", _TZ, nullable=False),
        sa.CheckConstraint("blocker_id <> blocked_id", name=op.f("ck_user_blocks_not_self")),
        _profile_fk("blocker_id", "user_blocks"),
        _profile_fk("blocked_id", "user_blocks"),
        sa.PrimaryKeyConstraint("blocker_id", "blocked_id", name=op.f("pk_user_blocks")),
    )
    op.create_index(op.f("ix_user_blocks_blocked_id"), "user_blocks", ["blocked_id"])
    op.create_table(
        "friend_invites",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=8), nullable=False),
        sa.Column("created_at", _TZ, nullable=False),
        _profile_fk("user_id", "friend_invites"),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_friend_invites")),
        sa.UniqueConstraint("code", name=op.f("uq_friend_invites_code")),
    )


def _create_groups() -> None:
    op.create_table(
        "groups",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("invite_code", sa.String(length=8), nullable=False),
        sa.Column("created_at", _TZ, nullable=False),
        sa.CheckConstraint(
            "char_length(name) BETWEEN 3 AND 40", name=op.f("ck_groups_name_length")
        ),
        _profile_fk("owner_id", "groups"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_groups")),
        sa.UniqueConstraint("invite_code", name=op.f("uq_groups_invite_code")),
    )
    op.create_index(op.f("ix_groups_owner_id"), "groups", ["owner_id"])
    op.create_table(
        "group_members",
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("joined_at", _TZ, nullable=False),
        sa.ForeignKeyConstraint(
            ["group_id"],
            ["groups.id"],
            name=op.f("fk_group_members_group_id_groups"),
            ondelete="CASCADE",
        ),
        _profile_fk("user_id", "group_members"),
        sa.PrimaryKeyConstraint("group_id", "user_id", name=op.f("pk_group_members")),
    )
    op.create_index(op.f("ix_group_members_user_id"), "group_members", ["user_id"])


def _create_notifications() -> None:
    op.create_table(
        "activity_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=30), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("title", sa.String(length=80), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("link", sa.String(length=200), nullable=False),
        sa.Column("created_at", _TZ, nullable=False),
        sa.Column("read_at", _TZ, nullable=True),
        sa.Column("push_status", sa.String(length=10), nullable=False),
        sa.Column("push_attempts", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "push_status IN ('pending', 'sent', 'skipped', 'failed')",
            name=op.f("ck_activity_events_push_status_valid"),
        ),
        _profile_fk("user_id", "activity_events"),
        _profile_fk("actor_id", "activity_events", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_activity_events")),
    )
    op.create_index("ix_activity_events_feed", "activity_events", ["user_id", "created_at", "id"])
    op.create_index(
        "ix_activity_events_push_pending",
        "activity_events",
        ["created_at"],
        postgresql_where=sa.text("push_status = 'pending'"),
    )
    op.create_table(
        "push_tokens",
        sa.Column("token", sa.String(length=200), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("platform", sa.String(length=10), nullable=False),
        sa.Column("created_at", _TZ, nullable=False),
        sa.Column("last_seen_at", _TZ, nullable=False),
        _profile_fk("user_id", "push_tokens"),
        sa.PrimaryKeyConstraint("token", name=op.f("pk_push_tokens")),
    )
    op.create_index(op.f("ix_push_tokens_user_id"), "push_tokens", ["user_id"])
