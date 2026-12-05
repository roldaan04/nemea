"""Contrato de `GET /rules`: las cifras del juego tal y como las aplica la API."""

from pydantic import BaseModel, Field


class PercentBand(BaseModel):
    top_percent: float = Field(description="Hasta qué porcentaje del grupo aplica (5 = top 5 %)")
    value: int


class LeagueRules(BaseModel):
    slots_per_week: int = Field(description="Retos de Liga por semana (R2), iguales para todos")
    week_starts: str = Field(description="Inicio de la semana de Liga, en texto")
    timezone: str
    settlement_delay_hours: int = Field(
        description="Horas tras el lunes 00:00 en que se reparten diamantes y XP de puesto"
    )


class ScoringRules(BaseModel):
    version: str
    podium: list[int] = Field(description="Puntos fijos del 1.º, 2.º y 3.º")
    bands: list[PercentBand] = Field(description="Puntos aproximados por percentil")
    minimum: int = Field(description="Mínimo para todo resultado validado")


class SeasonRules(BaseModel):
    validation_grace_days: int = Field(
        description="Días del mes siguiente en que aún se validan intentos de la temporada"
    )
    end_xp_first: int
    end_xp_podium: int
    end_xp_bands: list[PercentBand]
    end_xp_rest: int


class CoinRules(BaseModel):
    welcome: int
    weekly: int = Field(description="Monedas que llegan cada semana de Liga (R11)")
    weekly_activity: int = Field(description="Extra por semana con algún intento validado")


class DiamondRules(BaseModel):
    formula: str = Field(description="Cómo se calculan, en texto")
    top_points: int = Field(description="Puntos que dan el máximo de diamantes del reto")
    free_weekly_cap: int = Field(description="Tope semanal de diamantes en retos Libres")
    shop_available: bool = Field(description="False mientras la tienda sea «próximamente» (R17)")


class XpRules(BaseModel):
    base: int = Field(description="XP por cada participación con un intento validado")
    league_podium: list[int]
    league_bands: list[PercentBand]
    level_step: int = Field(description="El nivel n exige level_step · n · (n − 1) / 2 XP")
    level_thresholds: list[int] = Field(description="XP para empezar los niveles 1, 2, 3…")


class GameRules(BaseModel):
    """Las reglas en cifras para la guía de la app. Nada aquí cambia por pagar (R26)."""

    economy_version: str
    league: LeagueRules
    scoring: ScoringRules
    season: SeasonRules
    coins: CoinRules
    diamonds: DiamondRules
    xp: XpRules
