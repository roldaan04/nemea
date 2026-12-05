"""Avisos de la revisión (decisión #31): intento validado, no validado y logro desbloqueado."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.notifications import events
from app.modules.notifications.models import ActivityEvent
from tests.challenges.factories import add_challenge
from tests.participations.conftest import Player
from tests.participations.support import last_attempt_id, play_attempt, reject, start, validate


def _notices(session: Session, player: Player) -> dict[str, ActivityEvent]:
    rows = session.scalars(select(ActivityEvent).where(ActivityEvent.user_id == player.id))
    return {event.kind: event for event in rows}


def _play(
    client: TestClient, db_session: Session, player: Player, mode: str, value: int
) -> tuple[str, str]:
    challenge = add_challenge(db_session, title="Flexiones 1 minuto")
    pid = str(start(client, player.headers, challenge.id, mode).json()["id"])
    return pid, last_attempt_id(play_attempt(client, player.headers, pid, value))


def test_a_validated_league_attempt_announces_rank_and_points(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    pid, attempt_id = _play(client, db_session, player, "league", 1240)

    assert validate(client, reviewer.headers, attempt_id).status_code == 200

    notice = _notices(db_session, player)[events.KIND_ATTEMPT_VALIDATED]
    assert notice.title == "Intento validado"
    assert notice.body == (
        "«Flexiones 1 minuto»: 1.240 repeticiones. Vas 1.º y sumas 120 puntos esta semana."
    )
    assert notice.link == f"/participations/{pid}"
    assert notice.payload["league_rank"] == 1
    assert notice.payload["league_points"] == 120
    assert notice.actor_id is None
    assert notice.push_status == "pending"


def test_a_validated_free_attempt_has_no_rank(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    _, attempt_id = _play(client, db_session, player, "free", 42)

    validate(client, reviewer.headers, attempt_id)

    notice = _notices(db_session, player)[events.KIND_ATTEMPT_VALIDATED]
    assert notice.body == "«Flexiones 1 minuto»: 42 repeticiones validado. ¿Lo superas?"
    assert notice.payload["league_rank"] is None


def test_the_first_validation_announces_the_achievement(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    _, attempt_id = _play(client, db_session, player, "free", 42)

    validate(client, reviewer.headers, attempt_id)
    validate(client, reviewer.headers, attempt_id)  # repetir no duplica nada

    rows = list(
        db_session.scalars(
            select(ActivityEvent).where(
                ActivityEvent.user_id == player.id,
                ActivityEvent.kind == events.KIND_ACHIEVEMENT_UNLOCKED,
            )
        )
    )
    assert [row.payload["key"] for row in rows] == ["first_challenge"]
    assert rows[0].link == "/profile"


def test_a_rejection_tells_the_reason(
    client: TestClient, db_session: Session, player: Player, reviewer: Player
) -> None:
    pid, attempt_id = _play(client, db_session, player, "free", 42)

    reject(client, reviewer.headers, attempt_id, "  No se ve el pecho tocar el suelo.  ")
    reject(client, reviewer.headers, attempt_id, "No se ve el pecho tocar el suelo.")

    notices = _notices(db_session, player)
    notice = notices[events.KIND_ATTEMPT_REJECTED]
    assert notice.body == "«Flexiones 1 minuto»: No se ve el pecho tocar el suelo."
    assert notice.link == f"/participations/{pid}"
    assert events.KIND_ATTEMPT_VALIDATED not in notices
    rejected = db_session.scalars(
        select(ActivityEvent).where(ActivityEvent.kind == events.KIND_ATTEMPT_REJECTED)
    ).all()
    assert len(rejected) == 1


def test_format_result_by_metric() -> None:
    assert events.format_result(42, "count", "toques") == "42 toques"
    assert events.format_result(1240, "count", None) == "1.240"
    assert events.format_result(11950, "time", None) == "11,95 s"
