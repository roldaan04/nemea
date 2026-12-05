"""R21 + ADR 0011: el ranking de un reto es el mismo grupo (reto + semana) que reparte los puntos.

Puesto, empates y puntos coinciden con los de cada participación.
"""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge
from tests.participations.conftest import Player
from tests.ranking.support import participation, validated_league_entry


def test_challenge_ranking_matches_each_participation_score(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    players = [make_player() for _ in range(4)]
    challenge = add_challenge(db_session)
    ids = [
        validated_league_entry(client, p, reviewer, challenge.id, value)
        for p, value in zip(players, (40, 30, 30, 10), strict=True)
    ]

    for player, participation_id in zip(players, ids, strict=True):
        mine = client.get(f"/rankings/challenges/{challenge.id}", headers=player.headers).json()[
            "me"
        ]
        scored = participation(client, player, participation_id)
        assert (mine["rank"], mine["points"], mine["best_result"]) == (
            scored["league_rank"],
            scored["league_points"],
            scored["best_result"],
        )
