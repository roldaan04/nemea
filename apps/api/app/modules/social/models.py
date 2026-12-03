"""Modelos sociales (Fase 7, ADR 0008): amistades, bloqueos, invitaciones y grupos privados.

Todas las FK a `profiles` son `ON DELETE CASCADE`: borrar la cuenta borra su rastro social. Un
grupo cuyo dueño borra la cuenta pasa antes al miembro más antiguo (`groups.transfer_on_delete`).
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Friendship(Base):
    """Un par de usuarios, guardado una sola vez (`user_low < user_high`).

    `pending` = solicitud de `requested_by` al otro; `accepted` = amigos (mutuo).
    """

    __tablename__ = "friendships"
    __table_args__ = (
        CheckConstraint("user_low < user_high", name="ordered_pair"),
        CheckConstraint("status IN ('pending', 'accepted')", name="status_valid"),
        CheckConstraint("requested_by IN (user_low, user_high)", name="requester_in_pair"),
        Index("ix_friendships_user_high", "user_high"),
    )

    user_low: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    user_high: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    status: Mapped[str] = mapped_column(String(10))
    requested_by: Mapped[uuid.UUID]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserBlock(Base):
    """`blocker_id` bloquea a `blocked_id`: sin amistad ni solicitudes ni avisos entre ellos."""

    __tablename__ = "user_blocks"
    __table_args__ = (CheckConstraint("blocker_id <> blocked_id", name="not_self"),)

    blocker_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    blocked_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class FriendInvite(Base):
    """Código personal de invitación: abrirlo crea la amistad (ambos consienten: uno comparte el
    enlace, el otro lo abre). Se puede regenerar para invalidar el anterior."""

    __tablename__ = "friend_invites"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True
    )
    code: Mapped[str] = mapped_column(String(8), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Group(Base):
    __tablename__ = "groups"
    __table_args__ = (CheckConstraint("char_length(name) BETWEEN 3 AND 40", name="name_length"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(40))
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    invite_code: Mapped[str] = mapped_column(String(8), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GroupMember(Base):
    __tablename__ = "group_members"

    group_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
