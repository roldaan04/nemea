"""Regla R18: solo los Retos de Liga dan puntos de ranking.

Un reto Libre nunca puntúa, y uno de Liga solo puntúa cuando un revisor valida algún intento
(pendientes y rechazados no cuentan). Pagar no da puntos: no existe ningún endpoint que los
conceda; solo `recompute_group` al validar.
"""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.ranking.models import LedgerEntry, ParticipationScore
from tests.challenges.factories import add_challenge
from tests.participations.support import last_attempt_id, play_attempt, reject, start, validate
from tests.ranking.support import league_entry, participation
from tests.rules.conftest import Player


def _scores(db_session: Session) -> tuple[int, int]:
    return (
        db_session.scalar(select(func.count()).select_from(ParticipationScore)) or 0,
        db_session.scalar(
            select(func.count())
            .select_from(LedgerEntry)
            .where(LedgerEntry.asset == "ranking_points")
        )
        or 0,
    )


def test_a_validated_free_challenge_never_scores(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    challenge = add_challenge(db_session)
    pid = start(client, player.headers, challenge.id, "free").json()["id"]
    played = play_attempt(client, player.headers, pid, 40)

    assert validate(client, reviewer.headers, last_attempt_id(played)).status_code == 200

    final = participation(client, player, pid)
    assert final["best_result"] == 40
    assert final["league_points"] is None
    assert _scores(db_session) == (0, 0)


def test_league_scores_only_after_validation(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    played = league_entry(client, player, add_challenge(db_session).id, 15)
    assert played["league_points"] is None

    validate(client, reviewer.headers, last_attempt_id(played))

    final = participation(client, player, played["id"])
    assert (final["league_points"], final["league_rank"], final["league_field_size"]) == (
        120,
        1,
        1,
    )


def test_a_rejected_league_attempt_does_not_score(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    played = league_entry(client, player, add_challenge(db_session).id, 15)

    reject(client, reviewer.headers, last_attempt_id(played), "No se ve el conteo")

    assert participation(client, player, played["id"])["league_points"] is None
    assert _scores(db_session) == (0, 0)


def test_others_without_validation_do_not_count_in_the_field(
    *,
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    pending_player, validated_player = make_player(), make_player()
    league_entry(client, pending_player, challenge.id, 99)
    played = league_entry(client, validated_player, challenge.id, 10)

    validate(client, reviewer.headers, last_attempt_id(played))

    final = participation(client, validated_player, played["id"])
    assert (final["league_rank"], final["league_field_size"]) == (1, 1)
