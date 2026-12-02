"""Regla R6 (nemea-producto): cada reto define `max_attempts` (1, 2, 3…), igual para todos.

En la Fase 2 se protege que:
- la BD no admite un reto publicado sin intentos o con menos de 1;
- la API publica exactamente los intentos de cada reto, en todos los endpoints del catálogo;
- nada del catálogo depende de quién pregunta.
La parte de «los intentos no cambian por pagar» (R7, R8, R26) llega con las participaciones
(Fase 3).
"""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge
from tests.participations.support import add_profile, start


@pytest.mark.parametrize("max_attempts", [0, -1, None])
def test_a_published_challenge_must_define_at_least_one_attempt(
    db_session: Session, max_attempts: int | None
) -> None:
    with pytest.raises(IntegrityError):
        add_challenge(db_session, max_attempts=max_attempts)


def test_each_challenge_publishes_its_own_attempts_in_every_endpoint(
    client: TestClient, db_session: Session, auth_headers: AuthHeaders
) -> None:
    attempts_by_id = {
        str(add_challenge(db_session, max_attempts=n, sort_order=n, featured_rank=n).id): n
        for n in (1, 2, 3)
    }
    headers = auth_headers(uuid.uuid4())

    listed = client.get("/challenges", headers=headers).json()["items"]
    featured = client.get("/challenges/highlights", headers=headers).json()["featured"]
    assert {c["id"]: c["max_attempts"] for c in listed} == attempts_by_id
    assert {c["id"]: c["max_attempts"] for c in featured} == attempts_by_id
    for challenge_id, attempts in attempts_by_id.items():
        detail = client.get(f"/challenges/{challenge_id}", headers=headers).json()
        assert detail["max_attempts"] == attempts


def test_every_user_sees_the_same_catalog(
    client: TestClient, db_session: Session, auth_headers: AuthHeaders
) -> None:
    challenge = add_challenge(db_session, max_attempts=2)
    first_user, second_user = auth_headers(uuid.uuid4()), auth_headers(uuid.uuid4())

    for path in ("/challenges", "/challenges/highlights", f"/challenges/{challenge.id}"):
        first = client.get(path, headers=first_user)
        second = client.get(path, headers=second_user)
        assert first.status_code == second.status_code == 200
        assert first.json() == second.json(), path


def test_a_participation_keeps_the_attempts_it_started_with(
    client: TestClient, db_session: Session, auth_headers: AuthHeaders
) -> None:
    """ADR 0003 §7: la participación copia `max_attempts`; cambiar el reto no la afecta."""
    user_id = add_profile(db_session)
    headers = auth_headers(user_id)
    challenge = add_challenge(db_session, max_attempts=2)
    created = start(client, headers, challenge.id, "free").json()

    db_session.execute(update(Challenge).where(Challenge.id == challenge.id).values(max_attempts=5))
    fetched = client.get(f"/participations/{created['id']}", headers=headers).json()

    assert created["max_attempts"] == fetched["max_attempts"] == 2
