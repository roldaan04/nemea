"""Regla R20 + decisiones #1 y #12: la temporada es el mes natural en hora de Madrid.

- Una participación cuenta para la temporada del momento en que se crea.
- El día 1 del mes siguiente es margen para validar: lo pendiente aún suma a la anterior.
- El día 2 a las 00:00 la temporada se congela: sus puntos ya no cambian y la «actual» pasa a
  ser la del mes en curso.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.ranking.models import ParticipationScore
from app.modules.ranking.seasons import current_season, season_by_id, season_of
from tests.challenges.factories import add_challenge
from tests.participations.support import last_attempt_id, validate
from tests.ranking.support import league_entry, participation
from tests.rules.conftest import Clock, Player

MADRID = ZoneInfo("Europe/Madrid")


class TestSeasonWindows:
    @pytest.mark.parametrize(
        ("moment", "season"),
        [
            (datetime(2026, 11, 30, 22, 59, tzinfo=UTC), "2026-11"),  # 30 nov 23:59 Madrid
            (datetime(2026, 11, 30, 23, 0, tzinfo=UTC), "2026-12"),  # 1 dic 00:00 Madrid
            (datetime(2026, 12, 31, 22, 59, tzinfo=UTC), "2026-12"),
            (datetime(2026, 12, 31, 23, 0, tzinfo=UTC), "2027-01"),  # cambio de año
            (datetime(2027, 3, 31, 21, 59, tzinfo=UTC), "2027-03"),  # horario de verano (+2)
            (datetime(2027, 3, 31, 22, 0, tzinfo=UTC), "2027-04"),
        ],
    )
    def test_season_is_the_calendar_month_in_madrid(self, moment: datetime, season: str) -> None:
        assert season_of(moment, MADRID).id == season

    def test_window_limits_in_utc(self) -> None:
        window = season_by_id("2026-12", MADRID)
        assert window.starts_at == datetime(2026, 11, 30, 23, tzinfo=UTC)
        assert window.ends_at == datetime(2026, 12, 31, 23, tzinfo=UTC)
        assert window.freezes_at == datetime(2027, 1, 1, 23, tzinfo=UTC)  # 2 ene 00:00 Madrid

    @pytest.mark.parametrize(
        ("now", "current"),
        [
            (datetime(2026, 12, 31, 22, 59, tzinfo=UTC), "2026-12"),
            (datetime(2027, 1, 1, 10, tzinfo=UTC), "2026-12"),  # día 1: margen para validar
            (datetime(2027, 1, 1, 22, 59, tzinfo=UTC), "2026-12"),
            (datetime(2027, 1, 1, 23, 0, tzinfo=UTC), "2027-01"),  # día 2, 00:00 Madrid
        ],
    )
    def test_current_season_keeps_the_previous_one_during_the_grace_day(
        self, now: datetime, current: str
    ) -> None:
        assert current_season(now, MADRID).id == current

    @pytest.mark.parametrize(
        "bad", ["2026-13", "2026-00", "26-12", "2026-1", "abcd-ef", "2026-012"]
    )
    def test_rejects_malformed_ids(self, bad: str) -> None:
        with pytest.raises(ValueError, match="Temporada no válida"):
            season_by_id(bad, MADRID)

    def test_season_of_requires_an_aware_datetime(self) -> None:
        with pytest.raises(ValueError, match="zona horaria"):
            season_of(datetime(2026, 12, 1), MADRID)  # noqa: DTZ001 - caso de error


# Semana de Liga del lunes 28 de diciembre de 2026 al domingo 3 de enero de 2027: cruza meses.
DEC_30 = datetime(2026, 12, 30, 11, tzinfo=UTC)
JAN_1 = datetime(2027, 1, 1, 11, tzinfo=UTC)  # día de margen
JAN_2 = datetime(2027, 1, 2, 9, tzinfo=UTC)  # temporada de diciembre ya congelada


def _season_of_score(db_session: Session, participation_id: str) -> str | None:
    return db_session.scalar(
        select(ParticipationScore.season_id).where(
            ParticipationScore.participation_id == participation_id
        )
    )


def test_grace_day_validation_counts_and_frozen_points_do_not_change(
    *,
    client: TestClient,
    db_session: Session,
    clock: Clock,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    december_player, january_player = make_player(), make_player()
    clock.now = DEC_30
    december = league_entry(client, december_player, challenge.id, 20)

    clock.now = JAN_1
    validate(client, reviewer.headers, last_attempt_id(december))
    january = league_entry(client, january_player, challenge.id, 30)

    assert participation(client, december_player, december["id"])["league_points"] == 120
    assert _season_of_score(db_session, december["id"]) == "2026-12"

    clock.now = JAN_2
    validate(client, reviewer.headers, last_attempt_id(january))

    frozen = participation(client, december_player, december["id"])
    assert (frozen["league_points"], frozen["league_rank"], frozen["league_field_size"]) == (
        120,
        1,
        1,
    )
    fresh = participation(client, january_player, january["id"])
    assert (fresh["league_points"], fresh["league_rank"], fresh["league_field_size"]) == (120, 1, 2)
    assert _season_of_score(db_session, january["id"]) == "2027-01"


def test_a_participation_validated_after_its_season_froze_never_scores(
    *,
    client: TestClient,
    db_session: Session,
    clock: Clock,
    player: Player,
    reviewer: Player,
) -> None:
    clock.now = DEC_30
    december = league_entry(client, player, add_challenge(db_session).id, 20)

    clock.now = JAN_2
    assert validate(client, reviewer.headers, last_attempt_id(december)).status_code == 200

    final = participation(client, player, december["id"])
    assert final["best_result"] == 20
    assert final["league_points"] is None
