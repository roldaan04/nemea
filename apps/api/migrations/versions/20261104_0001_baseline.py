"""Baseline: punto de partida del esquema de NEMEA (sin tablas de negocio en la Fase 0).

Revision ID: 0001
Revises:
Create Date: 2026-11-04
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Intencionadamente vacía: fija el inicio del historial y valida la cadena de migraciones.
    pass


def downgrade() -> None:
    pass
