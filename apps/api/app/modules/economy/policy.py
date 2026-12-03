"""Parámetros de la economía y la progresión: configuración versionada.

`economy-v1` (Fase 6, ADR 0007) tenía un bonus de Liga reservado. `economy-v2` (ADR 0009,
2026-12-03) lo sustituye por monedas semanales en el saldo general, cobra la Liga de ese saldo y
reparte diamantes y XP de puesto al cerrar la semana. Cambiar cifras es crear una versión nueva; los
asientos ya escritos no se reescriben.
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import Final


@dataclass(frozen=True, slots=True)
class EconomyConfig:
    version: str
    # Monedas (R10): bienvenida al crear el perfil y 50 por semana con alguna validación.
    welcome_coins: int
    weekly_activity_coins: int
    # R11 (v2): monedas semanales que se suman al saldo general cada semana de Liga, siempre (se
    # abonan las semanas pendientes al volver). Cubren los 3 retos de Liga más caros: competir es
    # gratis aunque las monedas se puedan comprar (Fase 8).
    weekly_coins: int
    # R15 (v2): los diamantes y la XP de puesto se reparten al cerrar la semana de Liga, este tiempo
    # después del lunes 00:00 (margen para validar). Después solo pueden subir.
    settlement_delay: timedelta
    # R16 (v2): tope semanal de diamantes de retos Libres por persona (los Libres se pagan con
    # monedas, que serán comprables: limita convertir dinero en diamantes).
    free_weekly_diamond_cap: int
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


ECONOMY_V2: Final = EconomyConfig(
    version="economy-v2",
    welcome_coins=500,
    weekly_activity_coins=50,
    weekly_coins=450,
    settlement_delay=timedelta(hours=24),
    free_weekly_diamond_cap=200,
    xp_base=50,
    xp_podium=(50, 35, 25),
    xp_percentile_bands=((0.10, 15), (0.50, 5)),
    season_xp_first=1000,
    season_xp_podium=500,
    season_xp_bands=((0.10, 300), (0.50, 150)),
    season_xp_rest=50,
)
CURRENT_ECONOMY: Final = ECONOMY_V2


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
