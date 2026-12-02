"""Fixtures de Liga: reloj controlable y usuario con perfil."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import pytest
from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.modules.participations.router import get_now
from app.modules.review.models import StaffMember
from tests.auth_support import AuthHeaders
from tests.participations.support import WEDNESDAY, add_profile


@dataclass
class Clock:
    """Instante que ve la API (`get_now`). Los tests lo mueven para cruzar semanas."""

    now: datetime


@pytest.fixture
def clock(app: FastAPI) -> Clock:
    current = Clock(WEDNESDAY)
    app.dependency_overrides[get_now] = lambda: current.now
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
def player(make_player: Callable[[], Player], clock: Clock) -> Player:
    return make_player()


@pytest.fixture
def reviewer(make_player: Callable[[], Player], db_session: Session, clock: Clock) -> Player:
    """Usuario con rol de revisor (`staff_members`)."""
    staff = make_player()
    db_session.add(StaffMember(user_id=staff.id, role="validator"))
    db_session.flush()
    return staff
