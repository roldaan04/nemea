"""Contratos de salida del catálogo.

Compatibilidad con apps ya instaladas: `discipline`, `difficulty` y `metric.kind` se publican
como `string` (no enum cerrado en OpenAPI) para que añadir un valor no rompa los tipos generados;
el móvil muestra una etiqueta genérica si no lo conoce. Los cambios del contrato son aditivos.
"""

import uuid
from typing import Literal

from pydantic import BaseModel, Field

Better = Literal["higher", "lower"]


class DiamondReward(BaseModel):
    """Rango de diamantes por rendimiento en un reto validado (regla R15)."""

    min: int
    max: int


class ChallengeMetric(BaseModel):
    kind: str = Field(description="`count` (repeticiones) o `time` (tiempo). Puede crecer.")
    better: Better = Field(description="Qué resultado es mejor")
    unit_label: str = Field(description="Unidad para mostrar: «toques», «segundos»…")
    time_limit_seconds: int | None = Field(
        description="Duración fija del intento (p. ej. 60 en «Flexiones 1 minuto»), si la hay."
    )


class ChallengeSummary(BaseModel):
    """Reto tal como aparece en listados. No contiene nada que dependa del usuario."""

    id: uuid.UUID
    slug: str = Field(description="Identificador público estable (enlaces profundos)")
    title: str
    short_description: str
    discipline: str = Field(description="`basketball`, `football`, `athletics`, `strength`…")
    difficulty: str = Field(description="`easy`, `medium` o `hard`")
    league_eligible: bool = Field(
        description="Si es `false`, el reto es «Solo libre»: no se puede jugar como Liga (R1b)."
    )
    max_attempts: int = Field(description="Intentos por participación, iguales para todos (R6)")
    entry_cost_coins: int
    reward_diamonds: DiamondReward
    metric: ChallengeMetric
    image_url: str = Field(
        description="URL pública de la imagen. Si aún no se ha subido, el cliente muestra un hueco."
    )


class ChallengeDetail(ChallengeSummary):
    """Ficha completa del reto: reglas, validación, técnica, calentamiento y seguridad."""

    format: str
    scoring: str = Field(description="Qué cuenta como repetición o resultado válido")
    attempt_end: str = Field(description="Cuándo termina el intento")
    rules: list[str]
    validation: str = Field(description="Cómo debe grabarse el vídeo para validarlo")
    technique: str
    warm_up: list[str]
    safety: list[str]


class ChallengePage(BaseModel):
    items: list[ChallengeSummary]
    next_cursor: str | None = Field(
        description="Cursor opaco de la página siguiente, ligado al filtro usado; nulo al final."
    )


class ChallengeHighlights(BaseModel):
    """Retos para Inicio. Qué se destaca y recomienda lo decide el servidor."""

    featured: list[ChallengeSummary]
    recommended: list[ChallengeSummary]
