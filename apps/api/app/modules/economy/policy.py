"""Parámetros de la economía y la progresión (Fase 6, ADR 0007): configuración versionada.

Las cifras son provisionales de producto (decisiones #7, #8 y #9, 2026-12-03). Cambiarlas es crear
una versión nueva; los asientos ya escritos no se reescriben.
"""

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class EconomyConfig:
    version: str
    # Monedas generales (R10): bienvenida al crear el perfil y 50 por semana con alguna validación.
    welcome_coins: int
    weekly_activity_coins: int
    # R11 + decisión #7: bonus semanal reservado para la Liga; cubre los 3 retos más caros.
    # Lo que sobra caduca al acabar la semana de Liga y nunca paga Libres.
    league_weekly_bonus: int
    # R22: XP base por cada participación con algún intento validado (Liga o Libre).
    xp_base: int
    # R22: bonus por puesto en Liga (1.º, 2.º, 3.º) y por percentil (`rank / n` ≤ umbral).
    xp_podium: tuple[int, ...]
    xp_percentile_bands: tuple[tuple[float, int], ...]
    # R20 + R22: XP de fin de temporada por puesto final.
    season_xp_first: int
    season_xp_podium: int
    season_xp_bands: tuple[tuple[float, int], ...]
    season_xp_rest: int


ECONOMY_V1: Final = EconomyConfig(
    version="economy-v1",
    welcome_coins=500,
    weekly_activity_coins=50,
    league_weekly_bonus=450,
    xp_base=50,
    xp_podium=(50, 35, 25),
    xp_percentile_bands=((0.10, 15), (0.50, 5)),
    season_xp_first=1000,
    season_xp_podium=500,
    season_xp_bands=((0.10, 300), (0.50, 150)),
    season_xp_rest=50,
)
CURRENT_ECONOMY: Final = ECONOMY_V1


def league_position_xp(rank: int, n: int, config: EconomyConfig = CURRENT_ECONOMY) -> int:
    """XP extra por puesto en un grupo de Liga (R22). 0 fuera de las bandas."""
    if rank <= len(config.xp_podium):
        return config.xp_podium[rank - 1]
    return _band(rank / n, config.xp_percentile_bands, default=0)


def season_end_xp(rank: int, n: int, config: EconomyConfig = CURRENT_ECONOMY) -> int:
    """XP de fin de temporada según el puesto final (empates: mismo puesto, misma XP)."""
    if rank == 1:
        return config.season_xp_first
    podium_size = 3
    if rank <= podium_size:
        return config.season_xp_podium
    return _band(rank / n, config.season_xp_bands, default=config.season_xp_rest)


def performance_diamonds(points: int, diamonds_min: int, diamonds_max: int, top_points: int) -> int:
    """Diamantes por rendimiento (R15): mínimo del reto + extra proporcional a los puntos.

    `points` sale de la tabla R21 (`score_for`): 120 → `diamonds_max`; el último de un grupo grande
    queda cerca de `diamonds_min`. Todo validado recibe al menos el mínimo.
    """
    extra = (diamonds_max - diamonds_min) * points / top_points
    return diamonds_min + int(extra + 0.5)


def _band(percentile: float, bands: tuple[tuple[float, int], ...], *, default: int) -> int:
    for threshold, value in bands:
        if percentile <= threshold:
            return value
    return default
