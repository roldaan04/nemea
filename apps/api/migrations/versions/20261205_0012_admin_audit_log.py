"""Registro de auditoría inmutable del panel de revisión (ADR 0012, 2026-12-05).

Cada decisión (validar, rechazar), cada consulta de la cola (quién vio qué vídeos) y cada cambio
de rol queda en `admin_audit_log`. Un trigger impide modificar o borrar asientos; solo se permite
anonimizar `actor_id` y `target_user_id` cuando se borra la cuenta (FK `SET NULL`). TRUNCATE no
dispara triggers de fila (solo se usa en tests).

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-05
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0012"
down_revision: str | Sequence[str] | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ACTIONS = (
    "attempt_validated",
    "attempt_rejected",
    "queue_viewed",
    "staff_granted",
    "staff_revoked",
)

_IMMUTABLE_FUNCTION = """
CREATE FUNCTION admin_audit_log_immutable() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'admin_audit_log es inmutable: no se borran asientos';
    END IF;
    IF NEW.id = OLD.id AND NEW.action = OLD.action
       AND NEW.attempt_id IS NOT DISTINCT FROM OLD.attempt_id
       AND NEW.details = OLD.details AND NEW.created_at = OLD.created_at
       AND (NEW.actor_id IS NOT DISTINCT FROM OLD.actor_id OR NEW.actor_id IS NULL)
       AND (NEW.target_user_id IS NOT DISTINCT FROM OLD.target_user_id
            OR NEW.target_user_id IS NULL) THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'admin_audit_log es inmutable: solo se pueden anonimizar los usuarios';
END;
$$ LANGUAGE plpgsql;
"""


def upgrade() -> None:
    op.create_table(
        "admin_audit_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=30), nullable=False),
        sa.Column("target_user_id", sa.Uuid(), nullable=True),
        sa.Column("attempt_id", sa.Uuid(), nullable=True),
        sa.Column(
            "details",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "action IN (" + ", ".join(f"'{a}'" for a in _ACTIONS) + ")",
            name=op.f("ck_admin_audit_log_action_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["profiles.id"],
            name=op.f("fk_admin_audit_log_actor_id_profiles"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["target_user_id"],
            ["profiles.id"],
            name=op.f("fk_admin_audit_log_target_user_id_profiles"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_audit_log")),
    )
    op.create_index(
        "ix_admin_audit_log_actor_created", "admin_audit_log", ["actor_id", "created_at"]
    )
    op.execute(_IMMUTABLE_FUNCTION)
    op.execute(
        "CREATE TRIGGER admin_audit_log_immutable BEFORE UPDATE OR DELETE ON admin_audit_log "
        "FOR EACH ROW EXECUTE FUNCTION admin_audit_log_immutable()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER admin_audit_log_immutable ON admin_audit_log")
    op.execute("DROP FUNCTION admin_audit_log_immutable()")
    op.drop_index("ix_admin_audit_log_actor_created", table_name="admin_audit_log")
    op.drop_table("admin_audit_log")
