"""Contratos de la revisión de intentos (solo personal autorizado)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PendingAttempt(BaseModel):
    attempt_id: uuid.UUID
    participation_id: uuid.UUID
    username: str = Field(description="Del autor; nada más de su perfil")
    challenge_title: str
    metric_kind: str
    unit_label: str | None
    mode: str
    number: int
    declared_value: int = Field(description="Resultado que declara el usuario")
    video_duration_ms: int | None = Field(description="Duración declarada por la app")
    submitted_at: datetime
    video_url: str | None = Field(description="Descarga firmada de corta duración (10 min)")


class ReviewQueue(BaseModel):
    items: list[PendingAttempt]


class ValidateAttempt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: int | None = Field(
        default=None,
        description="Resultado correcto si difiere del declarado (por defecto, el declarado)",
    )


class RejectAttempt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(
        min_length=3,
        max_length=300,
        description="Motivo que verá el usuario (claro y respetuoso)",
    )


class ReviewResult(BaseModel):
    attempt_id: uuid.UUID
    validation_status: str
    validated_value: int | None
    rejection_reason: str | None
    reviewed_at: datetime | None
    participation_best_result: int | None
