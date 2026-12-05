"""Contratos de temporadas y rankings (Fase 5; detalle por reto, ADR 0011).

Un ranking muestra perfil público (usuario, nombre, avatar), puntos de ranking y, desde el
ADR 0011, la mejor marca VALIDADA de cada participación de Liga (lo que hay que batir). Nunca
intentos sueltos, pendientes, vídeos ni identificadores internos de otros usuarios. `status` se
publica como `string` porque puede crecer.
"""

import uuid
from datetime import date, datetime
from typing import Literal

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
    ahead: RankingEntry | None = Field(
        default=None,
        description="Quien va justo por delante de ti (ADR 0011); nulo si vas primero o no puntúas",
    )


class ChallengeRef(BaseModel):
    """Lo mínimo de un reto para mostrar y formatear una marca."""

    id: uuid.UUID
    slug: str
    title: str
    unit_label: str | None
    metric_kind: str = Field(description="`count` (repeticiones) o `time` (milisegundos)")
    better: Literal["higher", "lower"]


class ScoreItem(BaseModel):
    """De dónde salen unos puntos: una participación de Liga puntuada (R21)."""

    challenge: ChallengeRef
    league_week_start: date = Field(description="Lunes de la semana de Liga (Madrid)")
    best_result: int = Field(description="Mejor marca validada (R9): repeticiones o milisegundos")
    rank: int = Field(description="Puesto en el reto esa semana")
    field_size: int = Field(description="Participantes con marca validada en el reto esa semana")
    points: int


class ChallengeRankingEntry(BaseModel):
    rank: int = Field(description="Puesto de competición: los empatados comparten el mejor")
    username: str
    display_name: str
    avatar_url: str | None
    best_result: int = Field(description="Mejor marca validada (R9)")
    points: int | None = Field(
        description="Puntos de Liga de esa participación; nulo si su temporada ya estaba "
        "congelada cuando se validó (R20)"
    )
    is_me: bool


class ChallengeRankingResponse(BaseModel):
    challenge: ChallengeRef
    week_start: date
    is_current_week: bool
    previous_week: date
    next_week: date | None = Field(description="Nula en la semana en curso")
    entries: list[ChallengeRankingEntry] = Field(description="Primeros puestos, en orden")
    total_players: int
    me: ChallengeRankingEntry | None = Field(
        description="Tu fila aunque no estés entre los primeros; nula si no tienes marca validada"
    )


class ChallengeLeaders(BaseModel):
    """Un reto de Liga en la semana: quién va primero y dónde vas tú (ADR 0011)."""

    challenge: ChallengeRef
    leaders: list[ChallengeRankingEntry] = Field(
        description="Primer puesto (varios si empatan); vacío si nadie tiene marca validada"
    )
    total_players: int
    me: ChallengeRankingEntry | None = Field(description="Tu fila; nula sin marca validada")


class WeekLeadersResponse(BaseModel):
    week_start: date
    is_current_week: bool
    items: list[ChallengeLeaders] = Field(description="Un elemento por reto de Liga publicado")


class SeasonHistoryItem(BaseModel):
    """Una temporada cerrada del jugador: su clasificación final congelada (R20)."""

    season_id: str = Field(description="«AAAA-MM»")
    rank: int
    points: int
    participations: int = Field(description="Retos de Liga puntuados esa temporada")
    total_players: int = Field(description="Jugadores clasificados esa temporada")
