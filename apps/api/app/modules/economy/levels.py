"""Niveles (R23, decisión #9): acumulativos, nunca bajan de forma voluntaria ni se reinician.

El nivel `n` exige `100 · n · (n − 1) / 2` XP: N1 0 · N2 100 · N3 300 · N4 600 · N5 1.000.
Se deriva de la XP; no se guarda.
"""

from dataclasses import dataclass
from math import isqrt
from typing import Final

LEVEL_STEP_XP: Final = 100


@dataclass(frozen=True, slots=True)
class LevelProgress:
    level: int
    level_xp: int  # XP con la que empieza el nivel actual
    next_level_xp: int  # XP con la que empieza el siguiente


def xp_for_level(level: int) -> int:
    """Raises: ValueError si `level < 1`."""
    if level < 1:
        raise ValueError(f"Nivel no válido: {level}")
    return LEVEL_STEP_XP * level * (level - 1) // 2


def level_for(xp: int) -> int:
    """Mayor nivel cuyo umbral no supera `xp` (XP negativa cuenta como 0)."""
    if xp <= 0:
        return 1
    # n(n−1)/2 ≤ xp/100 → n ≤ (1 + √(1 + 8·xp/100)) / 2; se corrige el redondeo con enteros.
    level = (1 + isqrt(1 + 8 * xp // LEVEL_STEP_XP)) // 2
    while xp_for_level(level + 1) <= xp:
        level += 1
    while xp_for_level(level) > xp:
        level -= 1
    return level


def progress_for(xp: int) -> LevelProgress:
    level = level_for(xp)
    return LevelProgress(level, xp_for_level(level), xp_for_level(level + 1))
