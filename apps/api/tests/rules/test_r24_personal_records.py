"""Regla R24 + decisión #10: récords personales en Liga y Libre.

Tu mejor resultado validado por reto. Mejorarlo deja la celebración «Nuevo récord»; el primero
no (no hay récord que batir).
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.economy.support import NEXT_WEDNESDAY, validated_entry
from tests.rules.conftest import Clock, Player


def _records(client: TestClient, player: Player) -> list[tuple[str, int]]:
    items = client.get("/me/records", headers=player.headers).json()["items"]
    return [(i["challenge_title"], i["best_value"]) for i in items]


def _record_celebrations(client: TestClient, player: Player) -> list[dict[str, object]]:
    items = client.get("/me/celebrations", headers=player.headers).json()["items"]
    return [c["payload"] for c in items if c["kind"] == "record"]


def test_league_and_free_both_count_and_only_improvements_celebrate(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player, clock: Clock
) -> None:
    challenge = add_challenge(db_session, max_attempts=1)

    validated_entry(client, newcomer, reviewer, challenge.id, 20)  # Liga
    assert _records(client, newcomer) == [(challenge.title, 20)]
    assert _record_celebrations(client, newcomer) == []

    validated_entry(client, newcomer, reviewer, challenge.id, 15, mode="free")  # peor
    assert _records(client, newcomer) == [(challenge.title, 20)]

    clock.now = NEXT_WEDNESDAY
    validated_entry(client, newcomer, reviewer, challenge.id, 25, mode="free")  # mejor

    assert _records(client, newcomer) == [(challenge.title, 25)]
    [payload] = _record_celebrations(client, newcomer)
    assert (payload["previous"], payload["value"], payload["challenge_title"]) == (
        20,
        25,
        challenge.title,
    )


def test_lower_is_better_for_timed_challenges(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    challenge = add_challenge(
        db_session, metric_kind="time", better="lower", unit_label="s", max_attempts=1
    )

    validated_entry(client, newcomer, reviewer, challenge.id, 14_000, mode="free")
    validated_entry(client, newcomer, reviewer, challenge.id, 13_500, mode="free")

    assert _records(client, newcomer) == [(challenge.title, 13_500)]
