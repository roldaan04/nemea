"""Contratos del monedero, la progresión y las celebraciones (Fase 6).

Solo datos del usuario del token. `asset`, `reason` y `kind` se publican como `string` porque
pueden crecer sin romper apps instaladas.
"""

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class WalletResponse(BaseModel):
    coins: int = Field(description="Monedas generales (R10, R13)")
    diamonds: int = Field(description="Diamantes ganados por rendimiento (R14, R15)")
    xp: int
    level: int = Field(description="Nivel acumulativo (R23)")
    level_xp: int = Field(description="XP con la que empieza el nivel actual")
    next_level_xp: int = Field(description="XP con la que empieza el siguiente nivel")
    weekly_coins: int = Field(
        description="Monedas que se suman cada semana de Liga (R11, economy-v2); cubren la Liga"
    )
    league_week_start: date
    weekly_coins_next_at: datetime = Field(
        description="Cuándo llegan las próximas monedas semanales (lunes 00:00, hora de Madrid)"
    )


class Movement(BaseModel):
    id: uuid.UUID
    asset: str = Field(
        description="`coins`, `diamonds` o `xp` (y `coins_league_bonus` en movimientos antiguos)"
    )
    delta: int
    reason: str = Field(
        description="`welcome`, `weekly_coins`, `weekly_activity`, `league_entry`, `free_entry`, "
        "`participation_xp`, `league_position_xp`, `league_diamonds`, `free_diamonds`, "
        "`achievement` o `season_end_xp` (y `league_weekly_bonus` en movimientos antiguos). "
        "Puede crecer."
    )
    created_at: datetime
    challenge_title: str | None
    season_id: str | None


class MovementPage(BaseModel):
    items: list[Movement]
    next_cursor: str | None


class AchievementResponse(BaseModel):
    key: str
    title: str
    description: str
    reward_xp: int = Field(description="Los logros solo dan XP (R25, economy-v2)")
    unlocked_at: datetime | None = Field(description="Nulo si aún no lo tienes")


class AchievementList(BaseModel):
    items: list[AchievementResponse]


class RecordResponse(BaseModel):
    challenge_id: uuid.UUID
    challenge_title: str
    unit_label: str | None
    metric_kind: str
    best_value: int = Field(description="Repeticiones o milisegundos (R24)")
    achieved_at: datetime


class RecordList(BaseModel):
    items: list[RecordResponse]


class CelebrationResponse(BaseModel):
    id: uuid.UUID
    kind: str = Field(description="`record`, `achievement`, `level_up` o `season_end`")
    payload: dict[str, Any]
    created_at: datetime


class CelebrationList(BaseModel):
    items: list[CelebrationResponse]
