"""Puntuación de Liga (regla R21): función pura y tabla versionada.

`score_for(rank, n)` da los puntos de un puesto dentro de un grupo de `n` participantes
validados (mismo reto y misma semana de Liga, decisión #4):

- 1.º, 2.º y 3.º: puntos fijos (120, 110 y 105), aunque haya pocos participantes (decisión #6).
- Resto: por percentil `p = rank / n` (la fracción del grupo que queda en ese puesto o por
  delante), con **interpolación lineal** entre los puntos de anclaje de la tabla, para que dos
  resultados casi iguales no tengan saltos grandes.
- Todo participante validado recibe más de 0 puntos.
- Empates (decisión #5): se comparte el mejor puesto (ranking de competición «1, 2, 2, 4»);
  ver `competition_ranks`.

La tabla se identifica por `version`: cada puntuación guarda la versión con la que se calculó.
Cambiar la tabla es una versión nueva, nunca editar la anterior.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from itertools import pairwise
from typing import Final


@dataclass(frozen=True, slots=True)
class ScoringTable:
    version: str
    # Puntos fijos por puesto (1.º, 2.º, 3.º…).
    podium: tuple[int, ...]
    # (percentil, puntos), con percentil creciente de 0 a 1 y puntos no crecientes.
    anchors: tuple[tuple[float, float], ...]
    minimum: int


# R21 (nemea-producto), provisional: 1.º 120 · 2.º 110 · 3.º 105 · top 5 % ≈95 · top 10 % ≈90 ·
# top 20 % ≈80 · top 50 % ≈50 · top 70 % ≈30 · resto bajo pero > 0.
SCORING_TABLE_V1: Final = ScoringTable(
    version="r21-v1",
    podium=(120, 110, 105),
    anchors=(
        (0.0, 100.0),
        (0.05, 95.0),
        (0.10, 90.0),
        (0.20, 80.0),
        (0.50, 50.0),
        (0.70, 30.0),
        (1.0, 10.0),
    ),
    minimum=1,
)
CURRENT_TABLE: Final = SCORING_TABLE_V1


def score_for(rank: int, n: int, table: ScoringTable = CURRENT_TABLE) -> int:
    """Puntos de Liga del puesto `rank` (1 = mejor) en un grupo de `n` participantes.

    Raises:
        ValueError: si `n < 1` o `rank` no está entre 1 y `n`.
    """
    if n < 1 or not 1 <= rank <= n:
        raise ValueError(f"Puesto {rank} fuera de rango para {n} participantes")
    if rank <= len(table.podium):
        return table.podium[rank - 1]
    percentile = rank / n
    points = _interpolate(table.anchors, percentile)
    rounded = int(Decimal(str(points)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return max(table.minimum, rounded)


def competition_ranks(results: Sequence[int], *, higher_is_better: bool) -> list[int]:
    """Puesto de cada resultado (mismo orden que la entrada) con empates compartidos.

    Ranking de competición: el puesto es 1 + número de resultados estrictamente mejores, así
    que dos empatados en segundo lugar son ambos 2.º y el siguiente es 4.º.
    """
    ranks = []
    for value in results:
        better = sum(
            1 for other in results if (other > value if higher_is_better else other < value)
        )
        ranks.append(better + 1)
    return ranks


def _interpolate(anchors: tuple[tuple[float, float], ...], x: float) -> float:
    for (x0, y0), (x1, y1) in pairwise(anchors):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return anchors[-1][1]
