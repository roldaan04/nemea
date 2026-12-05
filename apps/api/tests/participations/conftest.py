"""Fixtures de Liga: reloj controlable y usuario con perfil."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import pytest
from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.modules.economy.router import get_now as economy_get_now
from app.modules.notifications.router import get_now as notifications_get_now
from app.modules.participations.router import get_now
from app.modules.ranking.router import get_now as ranking_get_now
from app.modules.review.models import StaffMember
from app.modules.review.router import get_now as review_get_now
from app.modules.social.router import get_now as social_get_now
from tests.auth_support import AuthHeaders
from tests.participations.support import WEDNESDAY, add_profile


@dataclass
class Clock:
    """Instante que ve la API (`get_now` de cada router). Los tests lo mueven para cruzar semanas
    o temporadas."""

    now: datetime


@pytest.fixture
def clock(app: FastAPI) -> Clock:
    current = Clock(WEDNESDAY)
    for dependency in (
        get_now,
        review_get_now,
        ranking_get_now,
        economy_get_now,
        social_get_now,
        notifications_get_now,
    ):
        app.dependency_overrides[dependency] = lambda: current.now
    return current


@dataclass
class Player:
    id: uuid.UUID
    headers: dict[str, str]


@pytest.fixture
def make_player(db_session: Session, auth_headers: AuthHeaders) -> Callable[[], Player]:
    def build() -> Player:
        user_id = add_profile(db_session)
        return Player(user_id, auth_headers(user_id))

    return build


@pytest.fixture
def make_newcomer(db_session: Session, auth_headers: AuthHeaders) -> Callable[[], Player]:
    """Jugador recién registrado: monedero real con las monedas de bienvenida y su asiento."""

    def build() -> Player:
        user_id = add_profile(db_session, coins=None)
        return Player(user_id, auth_headers(user_id))

    return build


@pytest.fixture
def newcomer(make_newcomer: Callable[[], Player], clock: Clock) -> Player:
    return make_newcomer()


@pytest.fixture
def player(make_player: Callable[[], Player], clock: Clock) -> Player:
    return make_player()


@pytest.fixture
def reviewer(
    make_player: Callable[[], Player],
    db_session: Session,
    clock: Clock,
    auth_headers: AuthHeaders,
) -> Player:
    """Usuario con rol de revisor (`staff_members`) y sesión con segundo factor (`aal2`)."""
    staff = make_player()
    db_session.add(StaffMember(user_id=staff.id, role="validator"))
    db_session.flush()
    return Player(staff.id, auth_headers(staff.id, aal="aal2"))
