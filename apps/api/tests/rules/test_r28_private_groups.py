"""Regla R28: grupos privados con ranking interno (mismos puntos de Liga) y avisos de cambio de
posición. El chat queda aplazado (moderación y menores, decisiones-pendientes #15).

Y con R18: crear o unirse a grupos nunca mueve puntos, monedas, diamantes ni XP.
"""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.ranking.models import LedgerEntry
from tests.challenges.factories import add_challenge
from tests.ranking.support import validated_league_entry
from tests.rules.conftest import Player
from tests.social.support import create_group, join


def test_group_has_internal_ranking_and_position_change_notices(
    client: TestClient,
    db_session: Session,
    make_player: Callable[[], Player],
    reviewer: Player,
) -> None:
    ana, bea = make_player(), make_player()
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    challenge = add_challenge(db_session)
    validated_league_entry(client, ana, reviewer, challenge.id, 30)
    validated_league_entry(client, bea, reviewer, challenge.id, 40)  # adelanta a Ana

    ranking = client.get(f"/groups/{group['id']}/ranking", headers=ana.headers).json()
    assert [(e["rank"], e["is_me"]) for e in ranking["entries"]] == [(1, False), (2, True)]
    kinds = [i["kind"] for i in client.get("/me/activity", headers=ana.headers).json()["items"]]
    assert "overtaken" in kinds


def test_groups_never_grant_anything_competitive_or_economic(
    client: TestClient, db_session: Session, make_player: Callable[[], Player], clock: object
) -> None:
    ana, bea = make_player(), make_player()

    def entries() -> int:
        return int(db_session.scalar(select(func.count()).select_from(LedgerEntry)) or 0)

    before = entries()
    group = create_group(client, ana)
    join(client, bea, group["invite_code"])
    client.post(f"/groups/{group['id']}/leave", headers=bea.headers)
    assert entries() == before
