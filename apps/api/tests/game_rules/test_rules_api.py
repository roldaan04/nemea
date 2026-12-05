"""`GET /rules`: las cifras de la guía salen de la misma configuración que aplica las reglas."""

import uuid
from typing import Any

from fastapi.testclient import TestClient

from app.modules.economy.levels import level_for
from app.modules.economy.policy import CURRENT_ECONOMY, performance_diamonds
from app.modules.participations.policy import LEAGUE_SLOTS_PER_WEEK
from app.modules.ranking.scoring import CURRENT_TABLE, score_for
from tests.auth_support import AuthHeaders


def _rules(client: TestClient, auth_headers: AuthHeaders) -> dict[str, Any]:
    response = client.get("/rules", headers=auth_headers(uuid.uuid4()))
    assert response.status_code == 200
    assert response.headers["cache-control"].startswith("private")
    body: dict[str, Any] = response.json()
    return body


def test_requires_a_token(client: TestClient) -> None:
    assert client.get("/rules").status_code == 401


def test_league_and_coins_match_policy(client: TestClient, auth_headers: AuthHeaders) -> None:
    rules = _rules(client, auth_headers)
    assert rules["league"]["slots_per_week"] == LEAGUE_SLOTS_PER_WEEK
    assert rules["league"]["timezone"] == "Europe/Madrid"
    assert rules["league"]["settlement_delay_hours"] == 24
    assert rules["coins"] == {
        "welcome": CURRENT_ECONOMY.welcome_coins,
        "weekly": CURRENT_ECONOMY.weekly_coins,
        "weekly_activity": CURRENT_ECONOMY.weekly_activity_coins,
    }
    assert rules["economy_version"] == CURRENT_ECONOMY.version


def test_scoring_matches_score_for(client: TestClient, auth_headers: AuthHeaders) -> None:
    scoring = _rules(client, auth_headers)["scoring"]
    assert scoring["version"] == CURRENT_TABLE.version
    assert scoring["podium"] == [score_for(1, 100), score_for(2, 100), score_for(3, 100)]
    for band in scoring["bands"]:
        rank = round(band["top_percent"])  # en un grupo de 100, top X % = puesto X
        if rank > len(scoring["podium"]):
            assert score_for(rank, 100) == band["value"]
    assert scoring["minimum"] >= 1


def test_diamonds_and_levels(client: TestClient, auth_headers: AuthHeaders) -> None:
    rules = _rules(client, auth_headers)
    top = rules["diamonds"]["top_points"]
    assert performance_diamonds(top, 30, 120, top) == 120
    assert rules["diamonds"]["shop_available"] is False  # R17
    thresholds = rules["xp"]["level_thresholds"]
    assert thresholds[:3] == [0, 100, 300]
    assert [level_for(xp) for xp in thresholds] == list(range(1, len(thresholds) + 1))
