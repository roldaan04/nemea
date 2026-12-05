"""Contratos de Liga y participaciones.

Solo se exponen datos del usuario del token: ningún esquema contiene resultados de otros.
`state` y los `reason` se publican como `string` (pueden crecer, p. ej. con la validación de la
Fase 4) para no romper apps instaladas.
"""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ParticipationMode = Literal["league", "free"]


class ParticipationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge_id: uuid.UUID
    mode: ParticipationMode = Field(description="R1: se elige antes del primer intento y no cambia")


class ParticipationChallenge(BaseModel):
    """Datos del reto para pintar la participación (los competitivos van en la participación)."""

    id: uuid.UUID
    slug: str
    title: str
    unit_label: str | None
    image_url: str | None


class AttemptResponse(BaseModel):
    id: uuid.UUID
    number: int
    status: str = Field(description="`in_progress`, `submitted` o `abandoned`. Puede crecer.")
    result_value: int | None = Field(
        description="Repeticiones o milisegundos. Provisional hasta la validación (Fase 4)."
    )
    started_at: datetime = Field(description="Hora del servidor al empezar el intento")
    submitted_at: datetime | None = Field(description="Hora del servidor al registrar el resultado")
    abandoned_at: datetime | None
    recording_started_at: datetime | None = Field(
        default=None,
        description="Desde aquí el intento cuenta como gastado. Sin marca, abandonar lo libera.",
    )
    has_video: bool
    video_duration_ms: int | None
    validation_status: str | None = Field(
        description="`pending`, `validated` o `rejected` (solo intentos registrados). Puede crecer."
    )
    validated_value: int | None = Field(description="Resultado aceptado por el revisor (R9)")
    rejection_reason: str | None
    reviewed_at: datetime | None


class VideoUploadCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_type: Literal["video/mp4", "video/quicktime"]


class VideoUploadResponse(BaseModel):
    """Subida directa a Storage: `PUT upload_url` con el archivo en bruto y estas cabeceras."""

    upload_url: str
    method: Literal["PUT"] = "PUT"
    headers: dict[str, str]
    max_bytes: int
    expires_in_seconds: int


class VideoConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_type: Literal["video/mp4", "video/quicktime"]
    duration_ms: int = Field(description="Duración medida por la app; la confirma el revisor")


class AttemptResultCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: int = Field(
        description="Resultado declarado: repeticiones (`count`) o milisegundos (`time`). Cuenta "
        "el valor que acepte el revisor."
    )
    video: VideoConfirmation = Field(description="Vídeo ya subido con la URL firmada (Fase 4)")


class ParticipationResponse(BaseModel):
    id: uuid.UUID
    challenge: ParticipationChallenge
    mode: ParticipationMode
    state: str = Field(description="`active`, `completed` o `expired` (ADR 0004). Puede crecer.")
    league_week_start: date | None = Field(description="Lunes de la semana de Liga (Madrid)")
    slot: int | None = Field(description="Hueco de Liga (1–3); nulo en Libres")
    closes_at: datetime | None = Field(description="Fin de la semana de Liga; nulo en Libres")
    max_attempts: int = Field(description="Copia del reto al crear la participación (R6)")
    metric_kind: str
    better: Literal["higher", "lower"]
    best_result: int | None = Field(
        description="Mejor resultado VALIDADO (R9): repeticiones o milisegundos. Nulo hasta que "
        "se valide algún intento."
    )
    league_points: int | None = Field(
        default=None,
        description="Puntos de ranking actuales (R21). Nulo en Libres y hasta que se valide algún "
        "intento. Pueden cambiar al validarse a otros del grupo hasta que se congele la temporada.",
    )
    league_rank: int | None = Field(
        default=None, description="Puesto en el grupo (mismo reto y semana); empates comparten"
    )
    league_field_size: int | None = Field(
        default=None, description="Participantes validados en el grupo"
    )
    xp_earned: int = Field(default=0, description="XP ganada con esta participación (R22)")
    diamonds_earned: int = Field(
        default=0,
        description="Diamantes ganados (R15). Se reparten al cerrar la semana; después solo suben.",
    )
    rewards_settle_at: datetime | None = Field(
        default=None,
        description="Cuándo se reparten diamantes y XP de puesto (cierre de la semana, lunes + "
        "24 h). Nulo hasta que se valide algún intento.",
    )
    rewards_settled: bool = Field(
        default=False, description="Ya se repartieron los diamantes y la XP de puesto"
    )
    created_at: datetime
    completed_at: datetime | None
    attempts: list[AttemptResponse] = Field(description="Intentos en orden")
    attempts_used: int = Field(description="Intentos empezados (en curso o cerrados)")
    attempt_in_progress_id: uuid.UUID | None = Field(
        description="Intento en curso, para «Continuar intento»"
    )


class ParticipationPage(BaseModel):
    items: list[ParticipationResponse]
    next_cursor: str | None = Field(description="Cursor opaco ligado al filtro `state` usado")


class LeagueSlot(BaseModel):
    slot: int
    participation: ParticipationResponse | None


class LeagueWeekResponse(BaseModel):
    """Semana de Liga del usuario. El número de huecos lo decide el backend (R2)."""

    week_start: date
    starts_at: datetime
    resets_at: datetime = Field(description="Instante (UTC) en que se reinician los huecos (R4)")
    slots_total: int
    slots_used: int
    slots: list[LeagueSlot]


class ModeAvailability(BaseModel):
    available: bool
    reason: str | None = Field(
        description="Liga: `challenge_unavailable`, `not_eligible`, `already_used_this_week`, "
        "`slots_exhausted` o `insufficient_coins`. Libre: `challenge_unavailable`, "
        "`participation_active` o `insufficient_coins`. Puede crecer."
    )


class ChallengeAvailability(BaseModel):
    """Qué puede hacer el usuario con un reto. Lo decide la API; el móvil solo lo muestra."""

    challenge_id: uuid.UUID
    league: ModeAvailability
    free: ModeAvailability
    league_slots_used: int
    league_slots_total: int
    league_resets_at: datetime
    entry_cost_coins: int = Field(default=0, description="Coste de entrada del reto")
    coins: int = Field(default=0, description="Tus monedas: pagan Liga y Libres (R11, R13)")
    open_participations: list[ParticipationResponse] = Field(
        description="Participaciones abiertas del usuario en este reto, para «Continuar»"
    )
