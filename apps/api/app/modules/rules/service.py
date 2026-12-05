"""Construye `GameRules` a partir de la configuración versionada de cada módulo.

No duplica cifras: lee las mismas constantes que aplican las reglas, así la guía de la app nunca
dice algo distinto de lo que hace el backend.
"""

from app.modules.economy.levels import LEVEL_STEP_XP, xp_for_level
from app.modules.economy.policy import CURRENT_ECONOMY, EconomyConfig
from app.modules.participations.policy import LEAGUE_SLOTS_PER_WEEK
from app.modules.ranking.scoring import CURRENT_TABLE, ScoringTable
from app.modules.ranking.seasons import VALIDATION_GRACE_DAYS
from app.modules.rules.schemas import (
    CoinRules,
    DiamondRules,
    GameRules,
    LeagueRules,
    PercentBand,
    ScoringRules,
    SeasonRules,
    XpRules,
)

LEVELS_SHOWN = 10
_SECONDS_PER_HOUR = 3600
# Percentiles de la tabla R21 que se enseñan (el resto se interpola).
_SCORING_PERCENTILES_SHOWN = (0.05, 0.10, 0.20, 0.50, 0.70)


def _bands(bands: tuple[tuple[float, int], ...]) -> list[PercentBand]:
    return [PercentBand(top_percent=round(t * 100, 2), value=v) for t, v in bands]


def _scoring_bands(table: ScoringTable) -> list[PercentBand]:
    anchors = dict(table.anchors)
    return [
        PercentBand(top_percent=round(p * 100, 2), value=round(anchors[p]))
        for p in _SCORING_PERCENTILES_SHOWN
        if p in anchors
    ]


def game_rules(
    *,
    timezone: str,
    economy: EconomyConfig = CURRENT_ECONOMY,
    table: ScoringTable = CURRENT_TABLE,
) -> GameRules:
    top_points = table.podium[0]
    return GameRules(
        economy_version=economy.version,
        league=LeagueRules(
            slots_per_week=LEAGUE_SLOTS_PER_WEEK,
            week_starts="lunes 00:00",
            timezone=timezone,
            settlement_delay_hours=int(
                economy.settlement_delay.total_seconds() // _SECONDS_PER_HOUR
            ),
        ),
        scoring=ScoringRules(
            version=table.version,
            podium=list(table.podium),
            bands=_scoring_bands(table),
            minimum=table.minimum,
        ),
        season=SeasonRules(
            validation_grace_days=VALIDATION_GRACE_DAYS,
            end_xp_first=economy.season_xp_first,
            end_xp_podium=economy.season_xp_podium,
            end_xp_bands=_bands(economy.season_xp_bands),
            end_xp_rest=economy.season_xp_rest,
        ),
        coins=CoinRules(
            welcome=economy.welcome_coins,
            weekly=economy.weekly_coins,
            weekly_activity=economy.weekly_activity_coins,
        ),
        diamonds=DiamondRules(
            formula=f"mínimo del reto + (máximo − mínimo) · puntos / {top_points}",
            top_points=top_points,
            free_weekly_cap=economy.free_weekly_diamond_cap,
            shop_available=False,
        ),
        xp=XpRules(
            base=economy.xp_base,
            league_podium=list(economy.xp_podium),
            league_bands=_bands(economy.xp_percentile_bands),
            level_step=LEVEL_STEP_XP,
            level_thresholds=[xp_for_level(n) for n in range(1, LEVELS_SHOWN + 1)],
        ),
    )
