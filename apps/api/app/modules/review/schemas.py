"""Contratos de la revisión de intentos (solo personal autorizado)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PendingAttempt(BaseModel):
    attempt_id: uuid.UUID
    participation_id: uuid.UUID
    username: str = Field(description="Del autor; nada más de su perfil")
    challenge_id: uuid.UUID
    challenge_title: str
    metric_kind: str
    unit_label: str | None
    better: str = Field(description="`higher` o `lower`: qué resultado es mejor")
    time_limit_seconds: int | None
    scoring: str | None = Field(description="Qué cuenta en el reto")
    validation: str | None = Field(description="Cómo debe grabarse para validarlo")
    mode: str
    number: int
    declared_value: int = Field(description="Resultado que declara el usuario")
    video_duration_ms: int | None = Field(description="Duración declarada por la app")
    submitted_at: datetime
    video_url: str | None = Field(description="Descarga firmada de corta duración (10 min)")


class ReviewQueue(BaseModel):
    items: list[PendingAttempt]
    total_pending: int = Field(description="Pendientes con los filtros aplicados")


class StaffProfile(BaseModel):
    """Quién está en el panel y con qué rol (ADR 0012)."""

    user_id: uuid.UUID
    username: str
    display_name: str
    role: Literal["validator", "admin"]


class ReviewHistoryItem(BaseModel):
    attempt_id: uuid.UUID
    username: str = Field(description="Autor del intento")
    challenge_title: str
    metric_kind: str
    unit_label: str | None
    mode: str
    declared_value: int
    validation_status: Literal["validated", "rejected"]
    validated_value: int | None
    rejection_reason: str | None
    reviewed_at: datetime
    reviewer_username: str | None = Field(description="Nulo si el revisor borró su cuenta")


class ReviewHistory(BaseModel):
    items: list[ReviewHistoryItem]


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
