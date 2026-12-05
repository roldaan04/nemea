"""`row_ahead` (ADR 0011, «Tu temporada»): quién va justo por delante."""

import uuid

from app.modules.ranking.service import RankingRow, row_ahead


def _row(rank: int, points: int, name: str) -> RankingRow:
    return RankingRow(
        user_id=uuid.uuid4(),
        username=name,
        display_name=name,
        avatar_url=None,
        rank=rank,
        points=points,
        participations=1,
    )


def test_the_last_better_ranked_player() -> None:
    rows = [_row(1, 340, "ana"), _row(2, 240, "bea"), _row(3, 100, "yo")]
    assert row_ahead(rows, rows[2]) is rows[1]


def test_with_a_tie_ahead_the_first_of_the_tied() -> None:
    rows = [_row(1, 340, "ana"), _row(2, 240, "bea"), _row(2, 240, "cris"), _row(4, 100, "yo")]
    assert row_ahead(rows, rows[3]) is rows[1]


def test_none_for_the_leader_or_tied_in_the_lead() -> None:
    rows = [_row(1, 340, "ana"), _row(1, 340, "yo"), _row(3, 100, "bea")]
    assert row_ahead(rows, rows[0]) is None
    assert row_ahead(rows, rows[1]) is None
