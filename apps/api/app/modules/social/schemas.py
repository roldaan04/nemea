"""Contratos de amistades, bloqueos, invitaciones y grupos (Fase 7).

Entre amigos y compañeros de grupo se publica el perfil público (usuario, nombre, avatar), el
nivel, los puntos de ranking y los récords validados; nunca vídeos ni intentos sueltos.
`user_id` se expone para poder actuar (aceptar, quitar, bloquear, expulsar).
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.economy.schemas import RecordResponse
from app.modules.social.policy import INVITE_CODE_PATTERN


class UserSummary(BaseModel):
    user_id: uuid.UUID
    username: str
    display_name: str
    avatar_url: str | None


class FriendItem(BaseModel):
    user: UserSummary
    level: int
    since: datetime = Field(description="Desde cuándo sois amigos")


class FriendList(BaseModel):
    items: list[FriendItem]


class FriendRequestItem(BaseModel):
    user: UserSummary
    created_at: datetime


class FriendRequests(BaseModel):
    incoming: list[FriendRequestItem] = Field(description="Te las han enviado: acepta o rechaza")
    outgoing: list[FriendRequestItem] = Field(description="Las has enviado tú: puedes cancelarlas")


class FriendRequestCreate(BaseModel):
    username: str = Field(min_length=1, max_length=30, description="Nombre de usuario exacto")


class FriendshipResult(BaseModel):
    status: Literal["pending", "accepted"] = Field(
        description="`accepted` si el otro ya te había enviado una solicitud (o usaste su enlace)"
    )
    user: UserSummary


class InviteCode(BaseModel):
    code: str
    path: str = Field(description="Ruta de la app para el enlace (`/invite/…` o `/join/…`)")


class InviteCodeInput(BaseModel):
    code: str = Field(min_length=8, max_length=12, description="Admite minúsculas y guiones")


class FriendProfile(BaseModel):
    user: UserSummary
    relationship: Literal["friend", "incoming_request"] = Field(
        description="`incoming_request`: aún no sois amigos; te ha enviado una solicitud pendiente"
    )
    level: int
    season_id: str
    season_points: int
    all_time_points: int
    records: list[RecordResponse] = Field(description="Récords validados, en orden del catálogo")


class BlockCreate(BaseModel):
    user_id: uuid.UUID


class BlockedUser(BaseModel):
    user: UserSummary
    blocked_at: datetime


class BlockList(BaseModel):
    items: list[BlockedUser]


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class GroupUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class GroupSummary(BaseModel):
    id: uuid.UUID
    name: str
    member_count: int
    is_owner: bool


class GroupList(BaseModel):
    items: list[GroupSummary]
    owned_count: int
    max_owned: int = Field(description="Grupos que puedes crear como máximo")


class GroupMemberItem(BaseModel):
    user: UserSummary
    joined_at: datetime
    is_owner: bool


class GroupDetail(BaseModel):
    id: uuid.UUID
    name: str
    invite_code: str = Field(pattern=INVITE_CODE_PATTERN)
    invite_path: str
    is_owner: bool
    member_count: int
    max_members: int
    members: list[GroupMemberItem] = Field(description="El dueño primero; después por antigüedad")


class GroupInvitesCreate(BaseModel):
    user_ids: list[uuid.UUID] = Field(
        min_length=1, max_length=50, description="Amigos a los que avisar"
    )


class GroupInvitesResult(BaseModel):
    invited: list[uuid.UUID] = Field(
        description="A quién se ha avisado ahora. No incluye a quien ya era miembro, ya tenía el "
        "aviso con este código o no es tu amigo."
    )


class GroupInvitePreview(BaseModel):
    group_id: uuid.UUID
    name: str
    owner: UserSummary
    member_count: int
    max_members: int
    is_member: bool
