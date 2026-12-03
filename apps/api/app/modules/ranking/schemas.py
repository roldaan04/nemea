"""Contratos de temporadas y rankings (Fase 5).

Un ranking muestra perfil público (usuario, nombre, avatar) y puntos de ranking; nunca resultados
de intentos ni identificadores internos de otros usuarios. `status` se publica como `string`
porque puede crecer.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class SeasonResponse(BaseModel):
    id: str = Field(description="«AAAA-MM»: mes natural en hora de Madrid")
    starts_at: datetime
    ends_at: datetime = Field(description="Fin del mes: lo creado después ya es de la siguiente")
    freezes_at: datetime = Field(
        description="Fin del día de margen para validar: a partir de aquí los puntos no cambian"
    )
    status: str = Field(
        description="`open` (en juego), `validating` (día de margen) o `closed` (congelada). "
        "Puede crecer."
    )


class RankingEntry(BaseModel):
    rank: int = Field(description="Puesto de competición: los empatados comparten el mejor")
    username: str
    display_name: str
    avatar_url: str | None
    points: int
    participations: int = Field(description="Participaciones de Liga que puntúan")
    is_me: bool


class RankingResponse(BaseModel):
    season: SeasonResponse | None = Field(description="Nulo en el ranking histórico")
    entries: list[RankingEntry] = Field(description="Primeros puestos, en orden")
    total_players: int
    me: RankingEntry | None = Field(
        description="Tu fila aunque no estés entre los primeros; nula si aún no puntúas"
    )
