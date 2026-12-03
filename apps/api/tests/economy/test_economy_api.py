"""Endpoints `/me/wallet`, `/me/wallet/movements`, `/me/achievements`, `/me/records` y
`/me/celebrations`: solo datos del usuario del token."""

import uuid
from collections.abc import Callable
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.modules.economy.ledger import Ledger, PendingEntry
from app.modules.economy.models import Celebration, PersonalRecord, Wallet
from app.modules.profiles import service as profiles_service
from app.modules.ranking.models import LedgerEntry
from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge
from tests.economy.support import movements, settle, validated_entry, wallet
from tests.participations.conftest import Player
from tests.participations.support import WEDNESDAY, start
from tests.ranking.committed_support import (
    NoopAdmin,
    committed_challenge,
    committed_staff,
    pending_league_attempt,
    validate_committed,
)
from tests.storage_support import FakeSupabaseStorage


class TestWallet:
    def test_requires_a_token(self, client: TestClient) -> None:
        assert client.get("/me/wallet").status_code == 401

    def test_requires_a_profile(self, client: TestClient, auth_headers: AuthHeaders) -> None:
        response = client.get("/me/wallet", headers=auth_headers(uuid.uuid4()))
        assert response.status_code == 404

    def test_newcomer_balances(self, client: TestClient, newcomer: Player) -> None:
        body = wallet(client, newcomer)
        assert body["coins"] == 500 + 450  # bienvenida + monedas de la semana
        assert body["league_week_start"] == "2026-11-30"
        assert body["weekly_coins_next_at"] == "2026-12-06T23:00:00Z"


class TestMovements:
    def test_pages_through_every_movement_newest_first(
        self, client: TestClient, db_session: Session, newcomer: Player
    ) -> None:
        ledger = Ledger()
        for minute in range(5):
            ledger.add(PendingEntry(newcomer.id, "xp", 10, "participation_xp", f"m{minute}"))
            ledger.flush(db_session, now=WEDNESDAY + timedelta(minutes=minute + 1))

        seen: list[str] = []
        cursor: str | None = None
        while True:
            params: dict[str, str | int] = {"limit": 2}
            if cursor:
                params["cursor"] = cursor
            page = client.get(
                "/me/wallet/movements", params=params, headers=newcomer.headers
            ).json()
            seen += [item["id"] for item in page["items"]]
            cursor = page["next_cursor"]
            if cursor is None:
                break

        expected = [
            str(i)
            for i in db_session.scalars(
                select(LedgerEntry.id)
                .where(LedgerEntry.user_id == newcomer.id)
                .order_by(LedgerEntry.created_at.desc(), LedgerEntry.id.desc())
            )
        ]
        assert seen == expected
        assert len(seen) == 6  # 5 de XP + la bienvenida

    def test_ranking_points_are_not_wallet_movements(
        self, client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
    ) -> None:
        challenge = add_challenge(db_session)
        validated_entry(client, newcomer, reviewer, challenge.id, 10)

        items = movements(client, newcomer)
        assert "ranking_points" not in {m["asset"] for m in items}
        entry = next(m for m in items if m["reason"] == "league_entry")
        assert entry["challenge_title"] == challenge.title

    @pytest.mark.parametrize("cursor", ["nope", "e30", "x" * 150])
    def test_rejects_a_malformed_cursor(
        self, client: TestClient, newcomer: Player, cursor: str
    ) -> None:
        response = client.get(
            "/me/wallet/movements", params={"cursor": cursor}, headers=newcomer.headers
        )
        assert response.status_code == 422
        assert response.json()["code"] == "invalid_cursor"

    def test_only_my_movements(
        self, client: TestClient, newcomer: Player, make_newcomer: Callable[[], Player]
    ) -> None:
        other = make_newcomer()
        mine = {m["id"] for m in movements(client, newcomer)}
        theirs = {m["id"] for m in movements(client, other)}
        assert mine.isdisjoint(theirs)


class TestCelebrations:
    def test_mark_seen_is_idempotent_and_hides_it(
        self, client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
    ) -> None:
        validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)
        pending = client.get("/me/celebrations", headers=newcomer.headers).json()["items"]
        assert pending
        target = pending[0]["id"]

        for _ in range(2):
            response = client.post(f"/me/celebrations/{target}/seen", headers=newcomer.headers)
            assert response.status_code == 204

        after = client.get("/me/celebrations", headers=newcomer.headers).json()["items"]
        assert target not in {c["id"] for c in after}

    def test_cannot_touch_someone_elses(
        self,
        client: TestClient,
        db_session: Session,
        newcomer: Player,
        make_newcomer: Callable[[], Player],
    ) -> None:
        celebration = Celebration(
            user_id=newcomer.id, kind="level_up", payload={"level": 2}, created_at=WEDNESDAY
        )
        db_session.add(celebration)
        db_session.flush()
        intruder = make_newcomer()

        response = client.post(f"/me/celebrations/{celebration.id}/seen", headers=intruder.headers)
        unknown = client.post(f"/me/celebrations/{uuid.uuid4()}/seen", headers=intruder.headers)

        assert response.status_code == unknown.status_code == 404
        assert db_session.get(Celebration, celebration.id).seen_at is None  # type: ignore[union-attr]


def test_participation_reports_what_it_earned(
    client: TestClient, db_session: Session, newcomer: Player, reviewer: Player
) -> None:
    pending = start(client, newcomer.headers, add_challenge(db_session).id, "league").json()
    assert (pending["xp_earned"], pending["diamonds_earned"]) == (0, 0)

    done = validated_entry(client, newcomer, reviewer, add_challenge(db_session).id, 10)
    assert (done["xp_earned"], done["diamonds_earned"], done["rewards_settled"]) == (50, 0, False)

    settle(db_session)
    closed = client.get(f"/participations/{done['id']}", headers=newcomer.headers).json()
    assert (closed["xp_earned"], closed["diamonds_earned"], closed["rewards_settled"]) == (
        100,
        50,
        True,
    )


def test_deleting_the_account_removes_projections_and_anonymizes_entries(
    committed_sessions: sessionmaker[Session],
) -> None:
    challenge_id = committed_challenge(committed_sessions)
    user_id, _, attempt_id = pending_league_attempt(
        committed_sessions, challenge_id, 10, coins=None
    )
    validate_committed(committed_sessions, committed_staff(committed_sessions), attempt_id)

    with committed_sessions() as session:
        profiles_service.delete_account(
            session,
            user_id,
            NoopAdmin(),
            profiles_service.Clock(now=WEDNESDAY, today=date(2026, 12, 2)),
            storage=FakeSupabaseStorage(),
        )

    with committed_sessions() as session:
        assert session.get(Wallet, user_id) is None
        assert session.scalars(select(PersonalRecord)).all() == []
        assert session.scalars(select(Celebration)).all() == []
        assert (
            session.scalars(select(LedgerEntry).where(LedgerEntry.user_id == user_id)).all() == []
        )
        assert session.scalars(select(LedgerEntry.asset).distinct()).all()  # siguen anonimizados
