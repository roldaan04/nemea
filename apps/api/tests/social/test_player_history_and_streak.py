"""Perfil de jugador: historial de temporadas cerradas y racha de semanas de Liga (bloque C)."""

import uuid
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.economy.achievements import league_streak
from app.modules.ranking.models import Season, SeasonStanding
from app.modules.ranking.seasons import season_by_id
from tests.challenges.factories import add_challenge
from tests.participations.conftest import Clock
from tests.participations.support import WEDNESDAY
from tests.ranking.support import validated_league_entry
from tests.social.conftest import Player

MADRID = ZoneInfo("Europe/Madrid")


def _profile(client: TestClient, viewer: Player, target: Player) -> dict[str, Any]:
    response = client.get(f"/players/{target.id}", headers=viewer.headers)
    assert response.status_code == 200, response.json()
    body: dict[str, Any] = response.json()
    return body


def _closed_season(
    session: Session, season_id: str, standings: list[tuple[uuid.UUID, int, int]]
) -> None:
    window = season_by_id(season_id, MADRID)
    session.add(
        Season(
            id=season_id,
            starts_at=window.starts_at,
            ends_at=window.ends_at,
            freezes_at=window.freezes_at,
            closed_at=window.freezes_at,
        )
    )
    session.flush()
    for user_id, rank, points in standings:
        session.add(
            SeasonStanding(
                season_id=season_id, user_id=user_id, rank=rank, points=points, participations=3
            )
        )
    session.flush()


def _monday(moment: datetime) -> date:
    local = moment.astimezone(MADRID).date()
    return local - timedelta(days=local.weekday())


class TestSeasonHistory:
    def test_closed_seasons_newest_first_with_field_size(
        self, client: TestClient, db_session: Session, make_player: Callable[[], Player]
    ) -> None:
        ana, bea, viewer = make_player(), make_player(), make_player()
        _closed_season(db_session, "2026-09", [(bea.id, 1, 300), (ana.id, 2, 200)])
        _closed_season(db_session, "2026-10", [(ana.id, 1, 340)])

        history = _profile(client, viewer, ana)["season_history"]

        assert history == [
            {
                "season_id": "2026-10",
                "rank": 1,
                "points": 340,
                "participations": 3,
                "total_players": 1,
            },
            {
                "season_id": "2026-09",
                "rank": 2,
                "points": 200,
                "participations": 3,
                "total_players": 2,
            },
        ]

    def test_no_closed_seasons(self, client: TestClient, make_player: Callable[[], Player]) -> None:
        ana = make_player()
        assert _profile(client, ana, ana)["season_history"] == []


class TestStreak:
    def test_consecutive_weeks_and_best(
        self,
        client: TestClient,
        db_session: Session,
        make_player: Callable[[], Player],
        reviewer: Player,
        clock: Clock,
    ) -> None:
        ana = make_player()
        for week in (0, 1, 3, 4, 5):
            clock.now = WEDNESDAY + timedelta(weeks=week)
            validated_league_entry(client, ana, reviewer, add_challenge(db_session).id, 10)

        streak = _profile(client, ana, ana)["streak"]
        assert streak == {"current_weeks": 3, "best_weeks": 3}

    def test_current_week_not_played_yet_keeps_it_alive(
        self,
        client: TestClient,
        db_session: Session,
        make_player: Callable[[], Player],
        reviewer: Player,
        clock: Clock,
    ) -> None:
        ana = make_player()
        for week in (0, 1):
            clock.now = WEDNESDAY + timedelta(weeks=week)
            validated_league_entry(client, ana, reviewer, add_challenge(db_session).id, 10)

        clock.now = WEDNESDAY + timedelta(weeks=2)
        assert _profile(client, ana, ana)["streak"] == {"current_weeks": 2, "best_weeks": 2}
        clock.now = WEDNESDAY + timedelta(weeks=3)
        assert _profile(client, ana, ana)["streak"] == {"current_weeks": 0, "best_weeks": 2}

    def test_without_league_weeks_there_is_no_streak(self, db_session: Session) -> None:
        streak = league_streak(db_session, uuid.uuid4(), current_week=_monday(datetime.now(UTC)))
        assert (streak.current, streak.best) == (0, 0)
