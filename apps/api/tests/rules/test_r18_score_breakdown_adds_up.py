"""R18 + ADR 0011: el desglose de un perfil son exactamente los puntos de Liga del ranking.

Solo cuentan las participaciones de Liga validadas; los Libres no aparecen en el desglose.
"""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.conftest import Player
from tests.participations.support import last_attempt_id, play_attempt, start, validate
from tests.ranking.support import validated_league_entry


def test_breakdown_sums_to_the_monthly_ranking_and_ignores_free(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea = make_player(), make_player()
    first, second, free_only = (
        add_challenge(db_session),
        add_challenge(db_session),
        add_challenge(db_session),
    )
    validated_league_entry(client, bea, reviewer, first.id, 50)
    validated_league_entry(client, ana, reviewer, first.id, 10)  # 2.º de 2: 110
    validated_league_entry(client, ana, reviewer, second.id, 10)  # 1.º de 1: 120
    free = start(client, ana.headers, free_only.id, "free").json()
    played = play_attempt(client, ana.headers, free["id"], 99)
    assert validate(client, reviewer.headers, last_attempt_id(played)).status_code == 200

    profile = client.get(f"/players/{ana.id}", headers=bea.headers).json()
    ranking = client.get("/rankings/season", headers=ana.headers).json()

    assert sorted(item["points"] for item in profile["season_scores"]) == [110, 120]
    assert {item["challenge"]["id"] for item in profile["season_scores"]} == {
        str(first.id),
        str(second.id),
    }
    assert sum(item["points"] for item in profile["season_scores"]) == ranking["me"]["points"]
    assert profile["season_points"] == ranking["me"]["points"]
    assert profile["season_rank"] == ranking["me"]["rank"]
