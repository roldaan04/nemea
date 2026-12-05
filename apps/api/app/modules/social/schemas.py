"""Contratos de amistades, bloqueos, invitaciones, grupos (Fase 7) y perfil de jugador (ADR 0011).

Perfil de jugador (cualquiera, salvo bloqueo): nivel, puntos, de dónde salen (reto, marca
validada, puesto) y récords. Lo que juega esta semana, solo para su círculo (amigos y compañeros
de grupo). Nunca vídeos ni intentos sueltos. `user_id` se expone solo cuando hay relación, para
poder actuar (aceptar, quitar, bloquear, expulsar).
"""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.economy.schemas import RecordResponse
from app.modules.ranking.schemas import ChallengeRef, ScoreItem, SeasonHistoryItem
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


PlayerRelationship = Literal["me", "friend", "incoming_request", "group_mate", "none"]


class PlayerSummary(BaseModel):
    user_id: uuid.UUID | None = Field(
        description="Solo si hay relación (tú, amigo, solicitud recibida o compañero de grupo): "
        "hace falta para actuar. Nulo para el resto"
    )
    username: str
    display_name: str
    avatar_url: str | None


class InPlayItem(BaseModel):
    """Un reto que el jugador está jugando esta semana (ADR 0011: solo para su círculo)."""

    challenge: ChallengeRef
    mode: Literal["league", "free"]
    state: str = Field(description="`active`, `completed` o `expired`. Puede crecer.")
    attempts_used: int
    max_attempts: int
    pending_validation: int = Field(description="Intentos enviados que esperan revisión")
    best_result: int | None = Field(description="Mejor marca validada (R9); nula si aún no hay")
    league_rank: int | None
    league_field_size: int | None
    league_points: int | None
    closes_at: datetime | None = Field(description="Fin de la semana de Liga; nulo en Libres")


class LeagueStreakResponse(BaseModel):
    """Semanas de Liga seguidas con algún intento validado. Solo informativo: no da recompensas."""

    current_weeks: int = Field(description="Racha viva (incluye la semana en curso o la anterior)")
    best_weeks: int = Field(description="La racha más larga")


class PlayerProfile(BaseModel):
    """Perfil competitivo de cualquier jugador (ADR 0011). Nunca vídeos ni intentos sueltos."""

    user: PlayerSummary
    relationship: PlayerRelationship
    level: int
    season_id: str
    season_points: int
    season_rank: int | None = Field(description="Puesto en el ranking mensual; nulo si no puntúa")
    all_time_points: int
    season_scores: list[ScoreItem] = Field(
        description="De dónde salen los puntos del mes: suma exactamente `season_points`"
    )
    league_week_start: date
    in_play: list[InPlayItem] | None = Field(
        description="Retos de esta semana (Liga) y Libres activos. Nulo si no eres tú, su amigo o "
        "su compañero de grupo"
    )
    records: list[RecordResponse] = Field(description="Récords validados, en orden del catálogo")
    season_history: list[SeasonHistoryItem] = Field(
        description="Temporadas cerradas en las que puntuó, la más reciente primero (máx. 12)"
    )
    streak: LeagueStreakResponse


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
