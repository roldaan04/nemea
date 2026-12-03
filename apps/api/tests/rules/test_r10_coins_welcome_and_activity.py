"""Regla R10 + decisiones del 2026-12-03: monedas que se ganan.

- 500 monedas de bienvenida al crear el perfil, con su asiento.
- 50 monedas por cada semana de Liga en la que te validan al menos un intento (Liga o Libre),
  una sola vez por semana.
- Las monedas semanales (450, R11) se prueban en `test_r11_weekly_coins.py`.
"""

import uuid
from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.ranking.models import LedgerEntry
from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge
from tests.economy.support import (
    NEXT_WEDNESDAY,
    assert_wallet_matches_ledger,
    reasons,
    validated_entry,
    wallet,
)
from tests.participations.support import last_attempt_id, play_attempt, reject, start
from tests.profiles.test_profiles_api import create
from tests.rules.conftest import Clock, Player


def test_creating_a_profile_grants_the_welcome_coins_once(
    client: TestClient, db_session: Session, auth_headers: AuthHeaders, clock: Clock
) -> None:
    user_id = uuid.uuid4()
    headers = auth_headers(user_id)
    assert create(client, headers).status_code == 201

    assert create(client, headers).status_code == 200  # repetición idempotente: sin otra bienvenida
    entries = db_session.query(LedgerEntry).filter_by(user_id=user_id).all()
    assert [(e.asset, e.delta, e.reason) for e in entries] == [("coins", 500, "welcome")]

    body = client.get("/me/wallet", headers=headers).json()
    # 500 de bienvenida + 450 de la semana en curso (R11).
    assert (body["coins"], body["diamonds"], body["xp"], body["level"]) == (950, 0, 0, 1)
    assert_wallet_matches_ledger(db_session, user_id)


def test_weekly_activity_coins_once_per_week_with_a_validation(
    *,
    client: TestClient,
    db_session: Session,
    newcomer: Player,
    reviewer: Player,
    clock: Clock,
) -> None:
    challenges = [add_challenge(db_session) for _ in range(3)]

    validated_entry(client, newcomer, reviewer, challenges[0].id, 10)
    validated_entry(client, newcomer, reviewer, challenges[1].id, 10)
    # 500 + 450 − 2 entradas de 100 + 50 de actividad (solo una vez en la misma semana).
    assert wallet(client, newcomer)["coins"] == 800

    clock.now = NEXT_WEDNESDAY
    validated_entry(client, newcomer, reviewer, challenges[2].id, 10)

    assert wallet(client, newcomer)["coins"] == 800 + 450 - 100 + 50
    activity = [r for r in reasons(client, newcomer, "coins") if r[0] == "weekly_activity"]
    assert activity == [("weekly_activity", 50), ("weekly_activity", 50)]
    assert_wallet_matches_ledger(db_session, newcomer.id)


def test_no_activity_coins_without_a_validated_attempt(
    *,
    client: TestClient,
    db_session: Session,
    newcomer: Player,
    reviewer: Player,
) -> None:
    challenge = add_challenge(db_session)
    pid = start(client, newcomer.headers, challenge.id, "league").json()["id"]
    played = play_attempt(client, newcomer.headers, pid, 10)
    assert (
        reject(client, reviewer.headers, last_attempt_id(played), "Vídeo cortado").status_code
        == 200
    )

    assert wallet(client, newcomer)["coins"] == 500 + 450 - 100  # solo la entrada


def test_free_validations_also_count_as_activity(
    client: TestClient,
    db_session: Session,
    make_newcomer: Callable[[], Player],
    reviewer: Player,
) -> None:
    athlete = make_newcomer()
    challenge = add_challenge(db_session, entry_cost_coins=100)

    validated_entry(client, athlete, reviewer, challenge.id, 10, mode="free")

    assert wallet(client, athlete)["coins"] == 500 + 450 - 100 + 50
