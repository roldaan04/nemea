"""Regla R21 + decisiones #4–#6: puntos de Liga por puesto dentro del grupo.

- Grupo = mismo reto y misma semana de Liga, solo participantes con algún intento validado (#4).
- Podio fijo: 120 / 110 / 105 aunque haya pocos participantes; 120 si estás solo (#6).
- Resto por percentil con interpolación lineal; siempre > 0.
- Empates: comparten el mejor puesto y los mismos puntos (#5).
- Se recalcula con cada validación hasta que se congela la temporada.
"""

from collections.abc import Callable
from itertools import pairwise

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.ranking.models import LedgerEntry
from app.modules.ranking.scoring import SCORING_TABLE_V1, competition_ranks, score_for
from tests.challenges.factories import add_challenge
from tests.ranking.support import participation, validated_league_entry
from tests.rules.conftest import Player


class TestScoreFor:
    def test_alone_gets_first_place_points(self) -> None:
        assert score_for(1, 1) == 120

    @pytest.mark.parametrize(("n", "expected"), [(2, [120, 110]), (3, [120, 110, 105])])
    def test_podium_is_fixed_even_in_small_groups(self, n: int, expected: list[int]) -> None:
        assert [score_for(rank, n) for rank in range(1, n + 1)] == expected

    @pytest.mark.parametrize(
        ("rank", "n", "expected"),
        [
            (4, 100, 96),  # p = 0,04 → entre 100 y 95
            (5, 100, 95),  # top 5 %
            (10, 100, 90),  # top 10 %
            (20, 100, 80),  # top 20 %
            (35, 100, 65),  # entre top 20 % (80) y top 50 % (50)
            (50, 100, 50),  # top 50 %
            (70, 100, 30),  # top 70 %
            (100, 100, 10),  # último
            (4, 4, 10),  # último de un grupo pequeño fuera del podio
        ],
    )
    def test_percentile_anchors_and_interpolation(self, rank: int, n: int, expected: int) -> None:
        assert score_for(rank, n) == expected

    @pytest.mark.parametrize("n", [1, 2, 3, 4, 7, 10, 33, 100, 1000])
    def test_points_never_increase_with_worse_rank_and_are_always_positive(self, n: int) -> None:
        points = [score_for(rank, n) for rank in range(1, n + 1)]
        assert all(a >= b for a, b in pairwise(points))
        assert min(points) >= SCORING_TABLE_V1.minimum > 0

    @pytest.mark.parametrize(("rank", "n"), [(0, 5), (6, 5), (1, 0), (-1, 3)])
    def test_rejects_ranks_outside_the_group(self, rank: int, n: int) -> None:
        with pytest.raises(ValueError, match="fuera de rango"):
            score_for(rank, n)


class TestCompetitionRanks:
    def test_ties_share_the_best_rank_and_skip_the_next(self) -> None:
        assert competition_ranks([30, 25, 25, 10], higher_is_better=True) == [1, 2, 2, 4]

    def test_lower_is_better_for_times(self) -> None:
        assert competition_ranks([12_000, 11_500, 12_000], higher_is_better=False) == [2, 1, 2]


def test_ties_share_the_same_points(
    *,
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    players = [make_player() for _ in range(4)]
    ids = [
        validated_league_entry(client, p, reviewer, challenge.id, value)
        for p, value in zip(players, [30, 25, 25, 10], strict=True)
    ]

    final = [participation(client, p, pid) for p, pid in zip(players, ids, strict=True)]
    ranks = [body["league_rank"] for body in final]
    points = [body["league_points"] for body in final]

    assert ranks == [1, 2, 2, 4]
    assert points == [120, 110, 110, score_for(4, 4)]


def test_points_are_recalculated_when_others_are_validated_and_logged_in_the_ledger(
    *,
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    first, second = make_player(), make_player()
    pid = validated_league_entry(client, first, reviewer, challenge.id, 20)
    assert participation(client, first, pid)["league_points"] == 120

    validated_league_entry(client, second, reviewer, challenge.id, 25)

    after = participation(client, first, pid)
    assert (after["league_points"], after["league_rank"], after["league_field_size"]) == (110, 2, 2)
    deltas = db_session.scalars(
        select(LedgerEntry.delta)
        .where(LedgerEntry.participation_id == after["id"], LedgerEntry.asset == "ranking_points")
        .order_by(LedgerEntry.idempotency_key)
    ).all()
    assert list(deltas) == [120, -10]
    assert sum(deltas) == after["league_points"]


def test_groups_are_per_challenge_and_week(
    *,
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    a, b = make_player(), make_player()
    pid_a = validated_league_entry(client, a, reviewer, add_challenge(db_session).id, 5)
    pid_b = validated_league_entry(client, b, reviewer, add_challenge(db_session).id, 50)

    assert participation(client, a, pid_a)["league_points"] == 120
    assert participation(client, b, pid_b)["league_points"] == 120
